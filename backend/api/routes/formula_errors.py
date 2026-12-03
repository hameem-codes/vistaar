"""Formula-error structural grouping API routes and response models (Task 03C)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import sqlite3
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.api.routes.projects import get_project_scoped_settings
from backend.config import Settings

router = APIRouter(prefix="/api/v1/formula-errors", tags=["formula-errors"])

FormulaReviewDecision = Literal[
    "confirmed_issue",
    "not_an_issue",
    "needs_clarification",
    "deferred",
]


class FormulaErrorGroupSummary(BaseModel):
    group_id: str
    group_type: str
    group_size: int
    root_candidate_count: int
    dependency_member_count: int
    workbooks: list[str]
    worksheets: list[str]
    error_types: list[str]
    confidence_label: str
    evidence_summary: str
    limitations: str
    has_cycles: bool
    review_status: str = "pending_review"


class RootCandidateModel(BaseModel):
    workbook: str
    worksheet: str
    cell: str
    formula: str
    cached_value: str
    original_classification: str
    candidate_reason: str


class DependencyMemberModel(BaseModel):
    workbook: str
    worksheet: str
    cell: str
    formula: str
    cached_value: str
    original_classification: str
    upstream_error_cells: list[str] = Field(default_factory=list)
    dependency_type: str


class DependencyEdgeModel(BaseModel):
    source_cell: str
    target_cell: str
    dependency_type: str
    relationship_description: str
    runtime_propagation_verified: bool = False


class FormulaErrorGroupsListResponse(BaseModel):
    total_matching: int
    limit: int
    offset: int
    items: list[FormulaErrorGroupSummary]


class FormulaErrorMembersResponse(BaseModel):
    group_id: str
    total_members: int
    limit: int
    offset: int
    items: list[dict[str, Any]]


class FormulaErrorGroupDetail(BaseModel):
    summary: FormulaErrorGroupSummary
    root_candidates: list[RootCandidateModel]
    dependency_members: list[DependencyMemberModel]
    dependency_edges: list[DependencyEdgeModel]
    evidence_explanation: str
    known_limitations: str


def _load_audit_json(settings: Settings, filename: str) -> Any:
    path = settings.resolved_processed_data_dir / "audits" / filename
    if not path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Formula-error audit artifact '{filename}' not found.",
        )
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Malformed formula-error audit artifact '{filename}': {exc}",
        )


def _latest_review_by_group(settings: Settings) -> dict[str, str]:
    with _review_db(settings) as conn:
        rows = conn.execute(
            "SELECT group_id, decision FROM formula_group_reviews ORDER BY updated_at_utc DESC"
        ).fetchall()
    latest: dict[str, str] = {}
    for r in rows:
        gid = str(r["group_id"])
        if gid not in latest:
            latest[gid] = str(r["decision"])
    return latest


def _to_group_summary(g: dict[str, Any], review_status: str = "pending_review") -> FormulaErrorGroupSummary:
    members = g.get("member_cells") or []
    roots = [m for m in members if m.get("role") == "root_candidate"]
    deps = [m for m in members if m.get("role") == "dependency_member"]
    return FormulaErrorGroupSummary(
        group_id=str(g["group_id"]),
        group_type=str(g["group_type"]),
        group_size=int(g.get("member_count", len(members))),
        root_candidate_count=len(roots),
        dependency_member_count=len(deps),
        workbooks=list(g.get("workbooks") or []),
        worksheets=list(g.get("worksheets") or []),
        error_types=list(g.get("error_types") or []),
        confidence_label=str(g.get("confidence_label") or "structural_dependency_only"),
        evidence_summary=str(g.get("evidence_summary") or ""),
        limitations=str(g.get("limitations") or ""),
        has_cycles=(g.get("group_type") == "cyclic_group"),
        review_status=review_status,
    )


@router.get("/summary", summary="Retrieve formula-error grouping summary")
def get_formula_error_summary(
    settings: Settings = Depends(get_project_scoped_settings),
) -> dict[str, Any]:
    data = _load_audit_json(settings, "formula_error_group_summary.json")
    if not isinstance(data, dict):
        raise HTTPException(status_code=500, detail="Malformed summary artifact.")
    return data


@router.get("/reviews/summary", summary="Retrieve officer review summary counts across all groups")
def get_formula_error_review_summary(
    settings: Settings = Depends(get_project_scoped_settings),
) -> dict[str, Any]:
    groups = _load_audit_json(settings, "formula_error_groups.json")
    if not isinstance(groups, list):
        raise HTTPException(status_code=500, detail="Malformed groups artifact.")
    latest = _latest_review_by_group(settings)
    by_decision = {
        "confirmed_issue": 0,
        "not_an_issue": 0,
        "needs_clarification": 0,
        "deferred": 0,
    }
    pending = 0
    for g in groups:
        dec = latest.get(str(g.get("group_id", "")))
        if dec in by_decision:
            by_decision[dec] += 1
        else:
            pending += 1
    return {
        "total_groups": len(groups),
        "pending_review": pending,
        "reviewed": len(groups) - pending,
        "by_decision": by_decision,
    }


@router.get(
    "/groups",
    response_model=FormulaErrorGroupsListResponse,
    summary="List and filter formula-error structural groups",
)
def list_formula_error_groups(
    workbook: str | None = Query(default=None),
    worksheet: str | None = Query(default=None),
    group_type: str | None = Query(default=None),
    error_type: str | None = Query(default=None),
    confidence_label: str | None = Query(default=None),
    cell_search: str | None = Query(default=None),
    review_status: str | None = Query(default=None),
    review_decision: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    settings: Settings = Depends(get_project_scoped_settings),
) -> FormulaErrorGroupsListResponse:
    groups = _load_audit_json(settings, "formula_error_groups.json")
    if not isinstance(groups, list):
        raise HTTPException(status_code=500, detail="Malformed groups artifact.")
    latest_reviews = _latest_review_by_group(settings)

    filtered = []
    for g in groups:
        gid = str(g.get("group_id", ""))
        rev = latest_reviews.get(gid, "pending_review")
        if review_status == "pending_review" and rev != "pending_review":
            continue
        if review_status == "reviewed" and rev == "pending_review":
            continue
        if review_decision and rev != review_decision:
            continue
        if workbook and workbook not in (g.get("workbooks") or []):
            continue
        if worksheet and not any(worksheet in ws for ws in (g.get("worksheets") or [])):
            continue
        if group_type and g.get("group_type") != group_type:
            continue
        if error_type and error_type not in (g.get("error_types") or []):
            continue
        if confidence_label and g.get("confidence_label") != confidence_label:
            continue
        if cell_search:
            q = cell_search.strip().upper()
            if not any(q in str(m.get("cell", "")).upper() for m in (g.get("member_cells") or [])):
                continue
        filtered.append(_to_group_summary(g, review_status=rev))

    paged = filtered[offset : offset + limit]
    return FormulaErrorGroupsListResponse(
        total_matching=len(filtered),
        limit=limit,
        offset=offset,
        items=paged,
    )


@router.get(
    "/groups/{group_id}",
    response_model=FormulaErrorGroupDetail,
    summary="Retrieve detailed evidence for a formula-error group",
)
def get_formula_error_group_detail(
    group_id: str,
    settings: Settings = Depends(get_project_scoped_settings),
) -> FormulaErrorGroupDetail:
    groups = _load_audit_json(settings, "formula_error_groups.json")
    if not isinstance(groups, list):
        raise HTTPException(status_code=500, detail="Malformed groups artifact.")
    match = next((g for g in groups if g.get("group_id") == group_id), None)
    if match is None:
        raise HTTPException(status_code=404, detail=f"Formula-error group '{group_id}' not found.")

    summary = _to_group_summary(match)
    members = match.get("member_cells") or []
    edges_raw = match.get("dependency_edges") or []

    upstream_by_target: dict[str, list[str]] = {}
    for e in edges_raw:
        upstream_by_target.setdefault(str(e.get("to")), []).append(str(e.get("from")))

    roots = [
        RootCandidateModel(
            workbook=str(m.get("workbook", "")),
            worksheet=str(m.get("worksheet", "")),
            cell=str(m.get("cell", "")),
            formula=str(m.get("formula", "")),
            cached_value=str(m.get("cached_value", "")),
            original_classification=str(m.get("original_classification", "")),
            candidate_reason="No upstream formula-error dependency in static graph.",
        )
        for m in members
        if m.get("role") == "root_candidate"
    ]

    deps = [
        DependencyMemberModel(
            workbook=str(m.get("workbook", "")),
            worksheet=str(m.get("worksheet", "")),
            cell=str(m.get("cell", "")),
            formula=str(m.get("formula", "")),
            cached_value=str(m.get("cached_value", "")),
            original_classification=str(m.get("original_classification", "")),
            upstream_error_cells=upstream_by_target.get(
                f"{m.get('worksheet', '')}!{m.get('cell', '')}", []
            ),
            dependency_type="static_reference",
        )
        for m in members
        if m.get("role") == "dependency_member"
    ]

    edges = [
        DependencyEdgeModel(
            source_cell=str(e.get("from", "")),
            target_cell=str(e.get("to", "")),
            dependency_type="cross-sheet"
            if str(e.get("from", "")).split("!")[0] != str(e.get("to", "")).split("!")[0]
            else "same-sheet",
            relationship_description=f"{e.get('to')} statically references {e.get('from')}",
            runtime_propagation_verified=False,
        )
        for e in edges_raw
    ]

    return FormulaErrorGroupDetail(
        summary=summary,
        root_candidates=roots,
        dependency_members=deps,
        dependency_edges=edges,
        evidence_explanation=summary.evidence_summary,
        known_limitations=summary.limitations,
    )


@router.get(
    "/groups/{group_id}/members",
    response_model=FormulaErrorMembersResponse,
    summary="Paginate members of a formula-error group",
)
def get_formula_error_group_members(
    group_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    settings: Settings = Depends(get_project_scoped_settings),
) -> FormulaErrorMembersResponse:
    groups = _load_audit_json(settings, "formula_error_groups.json")
    if not isinstance(groups, list):
        raise HTTPException(status_code=500, detail="Malformed groups artifact.")
    match = next((g for g in groups if g.get("group_id") == group_id), None)
    if match is None:
        raise HTTPException(status_code=404, detail=f"Formula-error group '{group_id}' not found.")

    members = match.get("member_cells") or []
    return FormulaErrorMembersResponse(
        group_id=group_id,
        total_members=len(members),
        limit=limit,
        offset=offset,
        items=members[offset : offset + limit],
    )


class FormulaGroupReviewCreate(BaseModel):
    decision: FormulaReviewDecision
    notes: str = ""
    reviewer: str | None = None


class FormulaGroupReviewPatch(BaseModel):
    decision: FormulaReviewDecision
    notes: str | None = None
    reviewer: str | None = None


class FormulaGroupReviewRecord(BaseModel):
    review_id: str
    group_id: str
    decision: FormulaReviewDecision
    notes: str
    reviewer: str | None = None
    previous_decision: FormulaReviewDecision | None = None
    created_at_utc: str
    updated_at_utc: str
    evidence_snapshot: dict[str, Any] | None = None
    evidence_changed: bool | None = None
    evidence_diff_fields: list[str] = Field(default_factory=list)


class FormulaGroupReviewHistoryEntry(BaseModel):
    history_id: str
    review_id: str
    group_id: str
    previous_decision: FormulaReviewDecision | None = None
    new_decision: FormulaReviewDecision
    notes: str
    reviewer: str | None = None
    changed_at_utc: str


class FormulaGroupReviewsResponse(BaseModel):
    group_id: str
    reviews: list[FormulaGroupReviewRecord]
    history: list[FormulaGroupReviewHistoryEntry]


def _review_db(settings: Settings) -> sqlite3.Connection:
    db_path = settings.resolved_processed_data_dir / "vistaar_workbench.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    with conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS formula_group_reviews (
                review_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                decision TEXT NOT NULL,
                notes TEXT NOT NULL,
                reviewer TEXT,
                previous_decision TEXT,
                created_at_utc TEXT NOT NULL,
                updated_at_utc TEXT NOT NULL,
                evidence_snapshot TEXT
            )
            """
        )
        cols = {
            r["name"] for r in conn.execute("PRAGMA table_info(formula_group_reviews)").fetchall()
        }
        if "evidence_snapshot" not in cols:
            conn.execute("ALTER TABLE formula_group_reviews ADD COLUMN evidence_snapshot TEXT")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS formula_group_review_history (
                history_id TEXT PRIMARY KEY,
                review_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                previous_decision TEXT,
                new_decision TEXT NOT NULL,
                notes TEXT NOT NULL,
                reviewer TEXT,
                changed_at_utc TEXT NOT NULL
            )
            """
        )
    return conn


def _build_evidence_snapshot(group: dict[str, Any]) -> dict[str, Any]:
    members = group.get("member_cells") or []
    roots = [
        {
            "workbook": m.get("workbook", ""),
            "worksheet": m.get("worksheet", ""),
            "cell": m.get("cell", ""),
            "formula": m.get("formula", ""),
            "cached_value": m.get("cached_value", ""),
            "original_classification": m.get("original_classification", ""),
        }
        for m in members
        if m.get("role") == "root_candidate"
    ][:10]
    deps = [
        {
            "workbook": m.get("workbook", ""),
            "worksheet": m.get("worksheet", ""),
            "cell": m.get("cell", ""),
            "formula": m.get("formula", ""),
            "cached_value": m.get("cached_value", ""),
            "original_classification": m.get("original_classification", ""),
        }
        for m in members
        if m.get("role") == "dependency_member"
    ][:10]
    all_roots = [m for m in members if m.get("role") == "root_candidate"]
    all_deps = [m for m in members if m.get("role") == "dependency_member"]
    all_edges = list(group.get("dependency_edges") or [])
    return {
        "group_id": group.get("group_id"),
        "group_type": group.get("group_type"),
        "member_count": group.get("member_count", len(members)),
        "workbooks": list(group.get("workbooks") or []),
        "worksheets": list(group.get("worksheets") or []),
        "error_types": list(group.get("error_types") or []),
        "root_candidates": roots,
        "dependency_members": deps,
        "dependency_edges": all_edges[:20],
        "is_partial": len(all_roots) > 10 or len(all_deps) > 10 or len(all_edges) > 20,
    }


def _ensure_group_exists(settings: Settings, group_id: str) -> dict[str, Any]:
    groups = _load_audit_json(settings, "formula_error_groups.json")
    if isinstance(groups, list):
        match = next((g for g in groups if g.get("group_id") == group_id), None)
        if match is not None:
            return match
    raise HTTPException(status_code=404, detail=f"Formula-error group '{group_id}' not found.")


@router.post(
    "/groups/{group_id}/reviews",
    response_model=FormulaGroupReviewRecord,
    summary="Record an officer review decision for a formula-error group",
)
def create_formula_group_review(
    group_id: str,
    payload: FormulaGroupReviewCreate,
    settings: Settings = Depends(get_project_scoped_settings),
) -> FormulaGroupReviewRecord:
    group = _ensure_group_exists(settings, group_id)
    snapshot = _build_evidence_snapshot(group)
    snapshot_json = json.dumps(snapshot)
    now = datetime.now(timezone.utc).isoformat()
    rid = f"frev_{uuid4().hex[:12]}"
    hid = f"fhist_{uuid4().hex[:12]}"
    with _review_db(settings) as conn:
        conn.execute(
            """
            INSERT INTO formula_group_reviews
            (review_id, group_id, decision, notes, reviewer, previous_decision, created_at_utc, updated_at_utc, evidence_snapshot)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (rid, group_id, payload.decision, payload.notes, payload.reviewer, None, now, now, snapshot_json),
        )
        conn.execute(
            """
            INSERT INTO formula_group_review_history
            (history_id, review_id, group_id, previous_decision, new_decision, notes, reviewer, changed_at_utc)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (hid, rid, group_id, None, payload.decision, payload.notes, payload.reviewer, now),
        )
    return FormulaGroupReviewRecord(
        review_id=rid,
        group_id=group_id,
        decision=payload.decision,
        notes=payload.notes,
        reviewer=payload.reviewer,
        previous_decision=None,
        created_at_utc=now,
        updated_at_utc=now,
        evidence_snapshot=snapshot,
        evidence_changed=False,
        evidence_diff_fields=[],
    )


@router.get(
    "/groups/{group_id}/reviews",
    response_model=FormulaGroupReviewsResponse,
    summary="Retrieve reviews and append-only history for a formula-error group",
)
def get_formula_group_reviews(
    group_id: str,
    settings: Settings = Depends(get_project_scoped_settings),
) -> FormulaGroupReviewsResponse:
    try:
        group = _ensure_group_exists(settings, group_id)
        current_snap = _build_evidence_snapshot(group)
    except HTTPException as exc:
        if exc.status_code != 404:
            raise
        current_snap = None
    with _review_db(settings) as conn:
        rev_rows = conn.execute(
            "SELECT * FROM formula_group_reviews WHERE group_id = ? ORDER BY updated_at_utc DESC",
            (group_id,),
        ).fetchall()
        hist_rows = conn.execute(
            "SELECT * FROM formula_group_review_history WHERE group_id = ? ORDER BY changed_at_utc DESC",
            (group_id,),
        ).fetchall()
    reviews: list[FormulaGroupReviewRecord] = []
    for r in rev_rows:
        d = dict(r)
        raw_snap = d.pop("evidence_snapshot", None)
        snap = json.loads(raw_snap) if raw_snap else None
        diff_fields = (
            [k for k in current_snap if snap.get(k) != current_snap.get(k)]
            if snap is not None and current_snap is not None
            else []
        )
        reviews.append(
            FormulaGroupReviewRecord(
                **d,
                evidence_snapshot=snap,
                evidence_changed=(
                    None if (snap is None or current_snap is None) else len(diff_fields) > 0
                ),
                evidence_diff_fields=diff_fields,
            )
        )
    return FormulaGroupReviewsResponse(
        group_id=group_id,
        reviews=reviews,
        history=[FormulaGroupReviewHistoryEntry(**dict(h)) for h in hist_rows],
    )


@router.patch(
    "/reviews/{review_id}",
    response_model=FormulaGroupReviewRecord,
    summary="Update an existing formula-error group review while preserving history",
)
def update_formula_group_review(
    review_id: str,
    payload: FormulaGroupReviewPatch,
    settings: Settings = Depends(get_project_scoped_settings),
) -> FormulaGroupReviewRecord:
    now = datetime.now(timezone.utc).isoformat()
    hid = f"fhist_{uuid4().hex[:12]}"
    with _review_db(settings) as conn:
        row = conn.execute(
            "SELECT * FROM formula_group_reviews WHERE review_id = ?",
            (review_id,),
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail=f"Review '{review_id}' not found.")
        prev_dec = row["decision"]
        new_notes = payload.notes if payload.notes is not None else row["notes"]
        new_rev = payload.reviewer if payload.reviewer is not None else row["reviewer"]
        conn.execute(
            """
            UPDATE formula_group_reviews
            SET decision = ?, notes = ?, reviewer = ?, previous_decision = ?, updated_at_utc = ?
            WHERE review_id = ?
            """,
            (payload.decision, new_notes, new_rev, prev_dec, now, review_id),
        )
        conn.execute(
            """
            INSERT INTO formula_group_review_history
            (history_id, review_id, group_id, previous_decision, new_decision, notes, reviewer, changed_at_utc)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (hid, review_id, row["group_id"], prev_dec, payload.decision, new_notes, new_rev, now),
        )
    return FormulaGroupReviewRecord(
        review_id=review_id,
        group_id=row["group_id"],
        decision=payload.decision,
        notes=new_notes,
        reviewer=new_rev,
        previous_decision=prev_dec,
        created_at_utc=row["created_at_utc"],
        updated_at_utc=now,
    )
