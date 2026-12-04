"""Pydantic models for AI Document Intelligence observations."""

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field

ObservationType = Literal[
    "direct_extraction",
    "ai_inferred_relationship",
    "ambiguous",
    "missing",
    "unverifiable",
]


class AIObservation(BaseModel):
    """Source-grounded AI observation (never auto-confirmed as an engineering finding)."""

    observation_id: str = Field(default_factory=lambda: f"obs-{uuid4().hex[:10]}")
    project_id: str | None = None
    document_id: str
    observation_type: ObservationType
    extracted_value: Any = None
    source_document: str
    source_page: int | None = None
    source_sheet: str | None = None
    source_cell_or_range: str | None = None
    supporting_evidence: str
    model_confidence: float | None = Field(default=None, description="Model-generated uncertainty score; not verified.")
    verification_status: Literal["unverified"] = "unverified"
    model_provider: str
    model_name: str
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class DocumentUnderstandingRequest(BaseModel):
    document_id: str
    source_document: str
    extracted_text: str
    source_page: int | None = None
    source_sheet: str | None = None


class EngineeringEntity(BaseModel):
    """Structured engineering entity grounded to source document evidence."""

    entity_type: Literal["project_info", "structure", "boq_item", "schedule_ref"]
    name: str
    chainage: str | None = None
    quantity: float | None = None
    unit: str | None = None
    rate: float | None = None
    amount: float | None = None
    dimensions: str | None = None
    source_excerpt: str
    source_page: int | None = None
    source_sheet: str | None = None
    source_cell_or_range: str | None = None
    extraction_type: Literal["direct", "inferred"] = "direct"
    is_ambiguous: bool = False


class DocumentUnderstandingResult(BaseModel):
    schema_version: str = "1.0"
    document_id: str
    source_document: str
    document_category: str = "unresolved"
    engineering_entities: list[str] = Field(default_factory=list)
    structured_entities: list[EngineeringEntity] = Field(default_factory=list)
    sections_and_tables: list[str] = Field(default_factory=list)
    cross_document_references: list[str] = Field(default_factory=list)
    missing_or_ambiguous: list[str] = Field(default_factory=list)
    observations: list[AIObservation] = Field(default_factory=list)


class AIStatusResponse(BaseModel):
    enabled: bool
    provider: str | None = None
    model: str | None = None
    approved_free_model: bool = False
    reason: str | None = None


AIObservationReviewDecision = Literal["accepted", "rejected", "needs_clarification", "deferred"]


class AIObservationReviewRequest(BaseModel):
    decision: AIObservationReviewDecision
    notes: str = ""
    reviewer: str | None = None


class AIObservationReviewRecord(BaseModel):
    observation_id: str
    project_id: str | None = None
    decision: AIObservationReviewDecision
    notes: str = ""
    reviewer: str | None = None
    updated_at_utc: str


class AIObservationReviewHistoryEntry(BaseModel):
    history_id: str
    observation_id: str
    previous_decision: AIObservationReviewDecision | None = None
    new_decision: AIObservationReviewDecision
    notes: str = ""
    reviewer: str | None = None
    changed_at_utc: str


class AIObservationDetailResponse(BaseModel):
    observation: AIObservation
    review: AIObservationReviewRecord | None = None
    history: list[AIObservationReviewHistoryEntry] = Field(default_factory=list)
