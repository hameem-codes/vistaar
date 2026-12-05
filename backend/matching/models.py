"""Entity matching and duplicate reconciliation models."""

from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field

from backend.normalization.models import DocumentReference


class MatchClassification(str, Enum):
    """Deterministic entity matching classification."""

    EXACT_MATCH = "exact_match"
    PROBABLE_MATCH = "probable_match"
    AMBIGUOUS_MATCH = "ambiguous_match"
    CONFLICT = "conflict"
    UNMATCHED = "unmatched"


class EntityMatch(BaseModel):
    """Cross-document or intra-document entity match result."""

    match_id: str
    entity_kind: str
    classification: MatchClassification
    left_entity_id: str
    right_entity_id: str | None = None
    left_summary: str
    right_summary: str | None = None
    left_sources: list[DocumentReference] = Field(default_factory=list)
    right_sources: list[DocumentReference] = Field(default_factory=list)
    normalized_chainage_diff_m: int | None = None
    effective_tolerance_m: int | None = None
    match_score: float | None = Field(default=None, ge=0.0, le=1.0)
    confidence_factors: dict[str, float | str | None] = Field(default_factory=dict)
    candidate_alternatives: list[str] = Field(default_factory=list)
    match_reasons: list[str] = Field(default_factory=list)
    ambiguity_reasons: list[str] = Field(default_factory=list)


class SourceClaim(BaseModel):
    """Single source-specific claim contributing to a canonical entity."""

    claim_id: str
    source_category: str | None = None
    source_file: str | None = None
    raw_name: str | None = None
    normalized_name: str | None = None
    raw_chainage: str | None = None
    canonical_chainage_m: int | None = None
    raw_dimensions: str | None = None
    span_count: int | None = None
    span_length_m: float | None = None
    quantity: float | None = None
    unit: str | None = None
    doc_ref: DocumentReference | None = None


class EntityConflict(BaseModel):
    """Unresolved conflict between two or more source claims on an entity."""

    conflict_id: str
    field: str
    claim_ids: list[str] = Field(default_factory=list)
    status: str = "unresolved"
    description: str
    difference: float | None = None
    unit: str | None = None


class CanonicalEntity(BaseModel):
    """Entity-centric multi-source representation."""

    entity_id: str
    entity_type: str
    canonical_chainage_m: int | None = None
    source_references: list[DocumentReference] = Field(default_factory=list)
    match_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    match_rationale: list[str] = Field(default_factory=list)
    alternative_candidates: list[str] = Field(default_factory=list)
    conflict_status: str = "resolved"
    claims: list[SourceClaim] = Field(default_factory=list)
    conflicts: list[EntityConflict] = Field(default_factory=list)
    overall_status: str | None = None


class MatchingReport(BaseModel):
    """Summary of entity matching, duplicate reconciliation, and ambiguities."""

    matched_at_utc: datetime
    total_matches_evaluated: int
    counts_by_classification: dict[str, int] = Field(default_factory=dict)
    tcs_reconciliation: dict[str, int | bool | str] = Field(default_factory=dict)
    structure_reconciliation: dict[str, int | str] = Field(default_factory=dict)
    matches: list[EntityMatch] = Field(default_factory=list)
    entities: list[CanonicalEntity] = Field(default_factory=list)
