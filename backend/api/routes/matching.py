"""Read-only API routes for persisted matching entities and ambiguous links."""

from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.api.routes.projects import get_project_scoped_settings
from backend.config import Settings
from backend.matching.models import (
    EntityConflict,
    EntityMatch,
    MatchClassification,
    MatchingReport,
    SourceClaim,
)
from backend.normalization.models import DocumentReference

router = APIRouter(prefix="/api/v1/matching", tags=["matching"])


class MatchingEntityItem(BaseModel):
    entity_id: str
    entity_type: str
    classification: str
    match_score: float | None = None
    confidence_factors: dict[str, float | str | None] = Field(default_factory=dict)
    left_summary: str
    right_summary: str | None = None
    normalized_chainage_diff_m: int | None = None
    effective_tolerance_m: int | None = None
    source_references: list[DocumentReference] = Field(default_factory=list)
    conflict_status: str = "resolved"
    overall_status: str | None = None
    claims: list[SourceClaim] = Field(default_factory=list)
    conflicts: list[EntityConflict] = Field(default_factory=list)
    alternative_candidates: list[str] = Field(default_factory=list)
    ambiguity_reasons: list[str] = Field(default_factory=list)


class MatchingEntitiesResponse(BaseModel):
    report_available: bool
    total: int
    items: list[MatchingEntityItem] = Field(default_factory=list)


class AmbiguousMatchesResponse(BaseModel):
    report_available: bool
    total: int
    candidate_scores_available: bool = False
    items: list[EntityMatch] = Field(default_factory=list)


def _load_matching_report(settings: Settings) -> MatchingReport | None:
    report_path = settings.resolved_processed_data_dir / "normalized" / "matching_report.json"
    if not report_path.exists():
        return None
    try:
        raw = json.loads(report_path.read_text(encoding="utf-8"))
        return MatchingReport.model_validate(raw)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Persisted matching report is malformed or unreadable.",
        ) from exc


@router.get("/entities", response_model=MatchingEntitiesResponse, summary="List canonical entities from latest matching report")
def get_matching_entities(
    settings: Settings = Depends(get_project_scoped_settings),
) -> MatchingEntitiesResponse:
    report = _load_matching_report(settings)
    if report is None:
        return MatchingEntitiesResponse(report_available=False, total=0, items=[])

    items: list[MatchingEntityItem] = []
    if report.entities:
        match_by_left = {m.left_entity_id: m for m in report.matches}
        for ent in report.entities:
            first_claim_id = ent.claims[0].claim_id if ent.claims else ent.entity_id.replace("ent_", "", 1)
            m = match_by_left.get(first_claim_id)
            items.append(
                MatchingEntityItem(
                    entity_id=ent.entity_id,
                    entity_type=ent.entity_type,
                    classification=m.classification.value if m else (ent.overall_status or ent.conflict_status),
                    match_score=ent.match_confidence if ent.match_confidence is not None else (m.match_score if m else None),
                    confidence_factors=m.confidence_factors if m else {},
                    left_summary=ent.claims[0].raw_name or ent.claims[0].raw_chainage or ent.entity_id if ent.claims else (m.left_summary if m else ent.entity_id),
                    right_summary=m.right_summary if m else None,
                    normalized_chainage_diff_m=m.normalized_chainage_diff_m if m else None,
                    effective_tolerance_m=m.effective_tolerance_m if m else None,
                    source_references=ent.source_references,
                    conflict_status=ent.conflict_status,
                    overall_status=ent.overall_status,
                    claims=ent.claims,
                    conflicts=ent.conflicts,
                    alternative_candidates=ent.alternative_candidates,
                    ambiguity_reasons=ent.match_rationale or (m.ambiguity_reasons if m else []),
                )
            )
    else:
        for m in report.matches:
            conflict_status = (
                "conflict"
                if m.classification == MatchClassification.CONFLICT
                else ("ambiguous" if m.classification == MatchClassification.AMBIGUOUS_MATCH else "resolved")
            )
            items.append(
                MatchingEntityItem(
                    entity_id=f"ent_{m.left_entity_id}",
                    entity_type=m.entity_kind,
                    classification=m.classification.value,
                    match_score=m.match_score,
                    confidence_factors=m.confidence_factors,
                    left_summary=m.left_summary,
                    right_summary=m.right_summary,
                    normalized_chainage_diff_m=m.normalized_chainage_diff_m,
                    effective_tolerance_m=m.effective_tolerance_m,
                    source_references=list(m.left_sources) + list(m.right_sources),
                    conflict_status=conflict_status,
                    overall_status=None,
                    claims=[],
                    conflicts=[],
                    alternative_candidates=m.candidate_alternatives,
                    ambiguity_reasons=m.ambiguity_reasons,
                )
            )
    return MatchingEntitiesResponse(report_available=True, total=len(items), items=items)


@router.get("/ambiguous", response_model=AmbiguousMatchesResponse, summary="List ambiguous matches from latest matching report")
def get_ambiguous_matches(
    settings: Settings = Depends(get_project_scoped_settings),
) -> AmbiguousMatchesResponse:
    report = _load_matching_report(settings)
    if report is None:
        return AmbiguousMatchesResponse(
            report_available=False,
            total=0,
            candidate_scores_available=False,
            items=[],
        )

    ambiguous = [m for m in report.matches if m.classification == MatchClassification.AMBIGUOUS_MATCH]
    return AmbiguousMatchesResponse(
        report_available=True,
        total=len(ambiguous),
        candidate_scores_available=False,
        items=ambiguous,
    )
