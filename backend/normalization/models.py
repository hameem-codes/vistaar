"""Normalized engineering data models with full source provenance."""

from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field

from backend.inventory.models import DocumentFormat
from backend.provenance.models import SourceLocator


class ChainageSystem(str, Enum):
    """Coordinate/stationing system to prevent silent mixing of distinct chainages."""

    DESIGN = "design_chainage"
    EXISTING = "existing_chainage"
    UNKNOWN = "unknown"


class RoadContext(str, Enum):
    """Roadway context for a chainage or entity."""

    MAIN_CARRIAGEWAY = "main_carriageway"
    SERVICE_ROAD = "service_road"
    SLIP_ROAD = "slip_road"
    CROSS_ROAD = "cross_road"
    AMBIGUOUS = "ambiguous"
    UNSPECIFIED = "unspecified"


class DocumentReference(BaseModel):
    """Provenance pointer back to a specific record inside an extracted document."""

    document_id: str
    file_name: str
    relative_path: str
    file_format: DocumentFormat
    reference: str
    source_locator: SourceLocator = Field(default_factory=SourceLocator)
    document_version_hash: str | None = None
    extraction_method: str | None = None
    tool_version: str | None = None
    extracted_at_utc: datetime | None = None
    confidence: float | None = None
    confidence_source: str | None = None


class ChainageReference(BaseModel):
    """Normalized chainage in integer metres alongside raw value and context."""

    raw_value: str
    normalized_metres: int | None = None
    chainage_format: str
    chainage_system: ChainageSystem = ChainageSystem.UNKNOWN
    road_context: RoadContext = RoadContext.UNSPECIFIED
    is_ambiguous: bool = False
    ambiguity_reason: str | None = None
    source_ref: DocumentReference


class ProjectAlignment(BaseModel):
    """High-level project alignment summary across source documents."""

    project_name: str
    highway_number: str
    design_start_chainage_m: int | None = None
    design_end_chainage_m: int | None = None
    design_length_m: int | None = None
    existing_start_chainage_m: int | None = None
    existing_end_chainage_m: int | None = None
    existing_length_m: int | None = None
    corridor_start_chainage_m: int | None = None
    corridor_end_chainage_m: int | None = None
    structure_chainage_min_m: int | None = None
    structure_chainage_max_m: int | None = None
    alignment_chainage_min_m: int | None = None
    alignment_chainage_max_m: int | None = None
    chainage_provenance: dict[str, str] = Field(default_factory=dict)
    kmz_placemark_count: int = 0
    source_refs: list[DocumentReference] = Field(default_factory=list)


class TcsSegment(BaseModel):
    """Normalized Typical Cross Section (TCS) corridor segment."""

    segment_id: str
    sr_no: int | None = None
    start_chainage: ChainageReference
    end_chainage: ChainageReference
    length_m: int
    tcs_reference: str
    description: str | None = None
    road_context: RoadContext = RoadContext.MAIN_CARRIAGEWAY
    canonical_key: str
    is_duplicate_representation: bool = False
    source_refs: list[DocumentReference] = Field(default_factory=list)


class StructureLifecycle(str, Enum):
    """Whether a structure is existing inventory or proposed in DPR."""

    PROPOSED = "proposed"
    EXISTING = "existing"
    UNKNOWN = "unknown"


class StructureEntity(BaseModel):
    """Normalized bridge, underpass, flyover, or culvert entity."""

    structure_id: str
    normalized_type: str
    raw_type: str
    structure_name: str | None = None
    chainage: ChainageReference
    dimensions_raw: str | None = None
    span_count: int | None = None
    span_length_m: float | None = None
    lifecycle: StructureLifecycle = StructureLifecycle.UNKNOWN
    canonical_key: str | None = None
    duplicate_occurrence_count: int = 1
    source_refs: list[DocumentReference] = Field(default_factory=list)


class BoqItem(BaseModel):
    """Normalized Bill of Quantities (BOQ) line item."""

    boq_id: str
    item_code: str | None = None
    item_description: str
    quantity: float | None = None
    unit: str | None = None
    rate: float | None = None
    amount: float | None = None
    section_name: str | None = None
    source_refs: list[DocumentReference] = Field(default_factory=list)


class NormalizationSummary(BaseModel):
    """Summary of normalized entities produced from Phase 2 JSONL files."""

    normalized_at_utc: datetime
    project_alignment: ProjectAlignment
    tcs_segments_raw_count: int
    tcs_segments_unique_count: int
    structures_raw_count: int
    structures_unique_count: int
    boq_items_count: int
    ambiguous_context_count: int
    unparseable_chainage_count: int
