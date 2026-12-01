"""Pydantic models for dataset inventory records and reports."""

from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class DocumentFormat(str, Enum):
    """Supported document file formats in Vistaar."""

    PDF = "pdf"
    XLSX = "xlsx"
    PPTX = "pptx"
    KMZ = "kmz"
    OTHER = "other"


class DocumentCategory(str, Enum):
    """Domain classification inferred from folder and filename conventions."""

    COST_ESTIMATE = "cost_estimate"
    PRESENTATION = "presentation"
    PLAN_AND_PROFILE = "plan_and_profile"
    ROAD_FURNITURE_DRAWING = "road_furniture_drawing"
    ALIGNMENT_KMZ = "alignment_kmz"
    CURVE_REPORT = "curve_report"
    DPR_REPORT = "dpr_report"
    PAVEMENT_DESIGN_REPORT = "pavement_design_report"
    TRAFFIC_SURVEY_REPORT = "traffic_survey_report"
    TECHNICAL_SCHEDULE = "technical_schedule"
    TYPICAL_CROSS_SECTION = "typical_cross_section"
    TCS_SCHEDULE = "tcs_schedule"
    UNCLASSIFIED = "unclassified"


class ProcessingStatus(str, Enum):
    """Lifecycle status of a dataset file within the Vistaar pipeline."""

    DISCOVERED = "discovered"
    QUEUED = "queued"
    EXTRACTED = "extracted"
    NORMALIZED = "normalized"
    FAILED = "failed"


class DatasetFileRecord(BaseModel):
    """Metadata and classification record for a single discovered file."""

    file_name: str
    relative_path: str
    folder_group: str
    extension: str
    format: DocumentFormat
    category: DocumentCategory
    size_bytes: int = Field(ge=0)
    size_mb: float = Field(ge=0.0)
    modified_at_utc: datetime
    processing_status: ProcessingStatus = ProcessingStatus.DISCOVERED


class DatasetInventoryReport(BaseModel):
    """Summary and per-file inventory for the configured datasets directory."""

    datasets_dir: str
    exists: bool
    scanned_at_utc: datetime
    total_files: int = Field(ge=0)
    total_size_bytes: int = Field(ge=0)
    total_size_mb: float = Field(ge=0.0)
    counts_by_format: dict[str, int] = Field(default_factory=dict)
    counts_by_category: dict[str, int] = Field(default_factory=dict)
    counts_by_status: dict[str, int] = Field(default_factory=dict)
    files: list[DatasetFileRecord] = Field(default_factory=list)
