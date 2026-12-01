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
    match_reasons: list[str] = Field(default_factory=list)
    ambiguity_reasons: list[str] = Field(default_factory=list)


class MatchingReport(BaseModel):
    """Summary of entity matching, duplicate reconciliation, and ambiguities."""

    matched_at_utc: datetime
    total_matches_evaluated: int
    counts_by_classification: dict[str, int] = Field(default_factory=dict)
    tcs_reconciliation: dict[str, int | bool | str] = Field(default_factory=dict)
    structure_reconciliation: dict[str, int | str] = Field(default_factory=dict)
    matches: list[EntityMatch] = Field(default_factory=list)
