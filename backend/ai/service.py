"""AI Document Understanding service & SQLite observation persistence."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from typing import Iterator
from uuid import uuid4

from backend.ai.models import (
    AIObservation,
    AIObservationDetailResponse,
    AIObservationReviewHistoryEntry,
    AIObservationReviewRecord,
    AIObservationReviewRequest,
    DocumentUnderstandingRequest,
    DocumentUnderstandingResult,
    EngineeringEntity,
)
from backend.ai.provider import AIProvider


@contextmanager
def _ai_db(processed_dir: Path) -> Iterator[sqlite3.Connection]:
    processed_dir.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(processed_dir / "vistaar_ai.db")
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_observations (
                observation_id TEXT PRIMARY KEY,
                project_id TEXT,
                document_id TEXT NOT NULL,
                observation_type TEXT NOT NULL,
                extracted_value TEXT,
                source_document TEXT NOT NULL,
                source_page INTEGER,
                source_sheet TEXT,
                source_cell_or_range TEXT,
                supporting_evidence TEXT NOT NULL,
                model_confidence REAL,
                verification_status TEXT NOT NULL,
                model_provider TEXT NOT NULL,
                model_name TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_observation_reviews (
                observation_id TEXT PRIMARY KEY,
                project_id TEXT,
                decision TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                reviewer TEXT,
                updated_at_utc TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_observation_review_history (
                history_id TEXT PRIMARY KEY,
                observation_id TEXT NOT NULL,
                previous_decision TEXT,
                new_decision TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                reviewer TEXT,
                changed_at_utc TEXT NOT NULL
            )
            """
        )
        conn.commit()
        yield conn
    finally:
        conn.close()


def understand_document(
    req: DocumentUnderstandingRequest,
    provider: AIProvider,
    processed_dir: Path,
    *,
    project_id: str | None = None,
) -> DocumentUnderstandingResult:
    """Run source-grounded document understanding and persist unverified AI observations."""
    prompt = (
        "Extract structured JSON with keys: document_category (string), "
        "engineering_entities (list of strings), sections_and_tables (list of strings), "
        "cross_document_references (list of strings), missing_or_ambiguous (list of strings), "
        "observations (list of objects with observation_type, extracted_value, supporting_evidence, model_confidence).\n"
        f"Document: {req.source_document}\nText:\n{req.extracted_text[:6000]}"
    )
    raw = provider.generate_structured(prompt)
    observations: list[AIObservation] = []
    for item in raw.get("observations") or []:
        if not isinstance(item, dict) or not item.get("supporting_evidence"):
            continue
        obs_type = item.get("observation_type", "ambiguous")
        if obs_type not in {"direct_extraction", "ai_inferred_relationship", "ambiguous", "missing", "unverifiable"}:
            obs_type = "ambiguous"
        raw_val = json.dumps(item.get("extracted_value"), ensure_ascii=False, sort_keys=True)
        det_key = f"{project_id or ''}|{req.document_id}|{obs_type}|{item['supporting_evidence']}|{raw_val}"
        obs_id = f"obs-{hashlib.sha256(det_key.encode('utf-8')).hexdigest()[:12]}"
        observations.append(
            AIObservation(
                observation_id=obs_id,
                project_id=project_id,
                document_id=req.document_id,
                observation_type=obs_type,
                extracted_value=item.get("extracted_value"),
                source_document=req.source_document,
                source_page=req.source_page,
                source_sheet=req.source_sheet,
                supporting_evidence=str(item["supporting_evidence"]),
                model_confidence=item.get("model_confidence"),
                verification_status="unverified",
                model_provider=provider.provider_name,
                model_name=provider.model_name,
            )
        )

    with _ai_db(processed_dir) as conn:
        for obs in observations:
            conn.execute(
                """
                INSERT OR IGNORE INTO ai_observations (
                    observation_id, project_id, document_id, observation_type, extracted_value,
                    source_document, source_page, source_sheet, source_cell_or_range,
                    supporting_evidence, model_confidence, verification_status,
                    model_provider, model_name, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    obs.observation_id,
                    obs.project_id,
                    obs.document_id,
                    obs.observation_type,
                    json.dumps(obs.extracted_value, ensure_ascii=False),
                    obs.source_document,
                    obs.source_page,
                    obs.source_sheet,
                    obs.source_cell_or_range,
                    obs.supporting_evidence,
                    obs.model_confidence,
                    obs.verification_status,
                    obs.model_provider,
                    obs.model_name,
                    obs.created_at,
                ),
            )
        conn.commit()

    structured_entities: list[EngineeringEntity] = []
    for ent in raw.get("structured_entities") or []:
        if not isinstance(ent, dict) or not ent.get("source_excerpt"):
            continue
        try:
            structured_entities.append(EngineeringEntity.model_validate(ent))
        except Exception:
            continue

    return DocumentUnderstandingResult(
        schema_version="1.0",
        document_id=req.document_id,
        source_document=req.source_document,
        document_category=str(raw.get("document_category") or "unresolved"),
        engineering_entities=[str(x) for x in (raw.get("engineering_entities") or [])],
        structured_entities=structured_entities,
        sections_and_tables=[str(x) for x in (raw.get("sections_and_tables") or [])],
        cross_document_references=[str(x) for x in (raw.get("cross_document_references") or [])],
        missing_or_ambiguous=[str(x) for x in (raw.get("missing_or_ambiguous") or [])],
        observations=observations,
    )


def list_ai_observations(processed_dir: Path, *, document_id: str | None = None) -> list[AIObservation]:
    """Retrieve persisted AI observations from the project-scoped SQLite database."""
    with _ai_db(processed_dir) as conn:
        if document_id:
            rows = conn.execute(
                "SELECT * FROM ai_observations WHERE document_id = ? ORDER BY created_at DESC",
                (document_id,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM ai_observations ORDER BY created_at DESC").fetchall()
    out: list[AIObservation] = []
    for r in rows:
        d = dict(r)
        if d.get("extracted_value") is not None:
            try:
                d["extracted_value"] = json.loads(d["extracted_value"])
            except Exception:
                pass
        out.append(AIObservation(**d))
    return out


def find_cross_document_candidates(processed_dir: Path, *, project_id: str | None = None) -> list[dict]:
    """Identify and persist unverified cross-document candidate matches in vistaar_ai.db."""
    obs_list = list_ai_observations(processed_dir)
    candidates: list[dict] = []
    with _ai_db(processed_dir) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_candidates (
                candidate_id TEXT PRIMARY KEY,
                project_id TEXT,
                source_observation_id TEXT NOT NULL,
                target_observation_id TEXT NOT NULL,
                source_document TEXT NOT NULL,
                target_document TEXT NOT NULL,
                matching_attributes TEXT NOT NULL,
                source_evidence TEXT NOT NULL,
                target_evidence TEXT NOT NULL,
                matching_method TEXT NOT NULL,
                is_ambiguous INTEGER NOT NULL DEFAULT 0,
                verification_status TEXT NOT NULL,
                rationale TEXT NOT NULL
            )
            """
        )
        for i, a in enumerate(obs_list):
            val_a = str(a.extracted_value or "").strip().lower()
            if not val_a:
                continue
            for b in obs_list[i + 1 :]:
                if a.document_id == b.document_id:
                    continue
                val_b = str(b.extracted_value or "").strip().lower()
                if not val_b:
                    continue
                if val_a == val_b:
                    method = "exact"
                    ambig = 0
                elif val_a in val_b or val_b in val_a:
                    method = "deterministic_heuristic"
                    ambig = 1
                else:
                    continue
                cid_raw = f"{project_id or ''}|{a.observation_id}|{b.observation_id}|{method}"
                cid = f"cand-{hashlib.sha256(cid_raw.encode('utf-8')).hexdigest()[:12]}"
                rec = {
                    "candidate_id": cid,
                    "project_id": project_id or a.project_id,
                    "source_observation_id": a.observation_id,
                    "target_observation_id": b.observation_id,
                    "source_document": a.source_document,
                    "target_document": b.source_document,
                    "matching_attributes": ["extracted_value"],
                    "source_evidence": a.supporting_evidence,
                    "target_evidence": b.supporting_evidence,
                    "matching_method": method,
                    "is_ambiguous": bool(ambig),
                    "verification_status": "unverified",
                    "rationale": f"Shared entity/value reference ({method}): '{a.extracted_value}'",
                }
                conn.execute(
                    """
                    INSERT OR IGNORE INTO ai_candidates (
                        candidate_id, project_id, source_observation_id, target_observation_id,
                        source_document, target_document, matching_attributes,
                        source_evidence, target_evidence, matching_method,
                        is_ambiguous, verification_status, rationale
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rec["candidate_id"],
                        rec["project_id"],
                        rec["source_observation_id"],
                        rec["target_observation_id"],
                        rec["source_document"],
                        rec["target_document"],
                        json.dumps(rec["matching_attributes"]),
                        rec["source_evidence"],
                        rec["target_evidence"],
                        rec["matching_method"],
                        ambig,
                        rec["verification_status"],
                        rec["rationale"],
                    ),
                )
                candidates.append(rec)
        conn.commit()
    return candidates


def get_ai_observation_detail(
    processed_dir: Path,
    observation_id: str,
    *,
    project_id: str | None = None,
) -> AIObservationDetailResponse | None:
    """Retrieve a persisted AI observation, its current review, and append-only history."""
    with _ai_db(processed_dir) as conn:
        row = conn.execute(
            "SELECT * FROM ai_observations WHERE observation_id = ?",
            (observation_id,),
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        if project_id is not None and d.get("project_id") != project_id:
            return None
        if d.get("extracted_value") is not None:
            try:
                d["extracted_value"] = json.loads(d["extracted_value"])
            except Exception:
                pass
        rev_row = conn.execute(
            "SELECT * FROM ai_observation_reviews WHERE observation_id = ?",
            (observation_id,),
        ).fetchone()
        hist_rows = conn.execute(
            "SELECT * FROM ai_observation_review_history WHERE observation_id = ? ORDER BY changed_at_utc DESC",
            (observation_id,),
        ).fetchall()
    return AIObservationDetailResponse(
        observation=AIObservation(**d),
        review=AIObservationReviewRecord(**dict(rev_row)) if rev_row else None,
        history=[AIObservationReviewHistoryEntry(**dict(h)) for h in hist_rows],
    )


def review_ai_observation(
    processed_dir: Path,
    observation_id: str,
    req: AIObservationReviewRequest,
    *,
    project_id: str | None = None,
) -> AIObservationDetailResponse | None:
    """Record an officer review decision on a persisted AI observation (append-only history)."""
    now = datetime.now(timezone.utc).isoformat()
    with _ai_db(processed_dir) as conn:
        obs_row = conn.execute(
            "SELECT * FROM ai_observations WHERE observation_id = ?",
            (observation_id,),
        ).fetchone()
        if not obs_row:
            return None
        if project_id is not None and obs_row["project_id"] != project_id:
            return None
        prev_row = conn.execute(
            "SELECT decision FROM ai_observation_reviews WHERE observation_id = ?",
            (observation_id,),
        ).fetchone()
        prev_decision = prev_row["decision"] if prev_row else None
        conn.execute(
            """
            INSERT INTO ai_observation_reviews (observation_id, project_id, decision, notes, reviewer, updated_at_utc)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(observation_id) DO UPDATE SET
                decision = excluded.decision,
                notes = excluded.notes,
                reviewer = excluded.reviewer,
                updated_at_utc = excluded.updated_at_utc
            """,
            (observation_id, obs_row["project_id"], req.decision, req.notes.strip(), req.reviewer, now),
        )
        conn.execute(
            """
            INSERT INTO ai_observation_review_history (
                history_id, observation_id, previous_decision, new_decision, notes, reviewer, changed_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (f"aih-{uuid4().hex[:10]}", observation_id, prev_decision, req.decision, req.notes.strip(), req.reviewer, now),
        )
        conn.commit()
    return get_ai_observation_detail(processed_dir, observation_id, project_id=project_id)
