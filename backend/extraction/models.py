"""Pydantic models for Vistaar document extraction records and run summaries."""

from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field

from backend.inventory.models import DocumentCategory, DocumentFormat
from backend.provenance.models import SourceLocator


class ExtractionStatus(str, Enum):
    """Outcome status for an individual record or document extraction."""

    SUCCESS = "success"
    PARTIAL = "partial"
    EMPTY = "empty"
    ERROR = "error"
    SKIPPED = "skipped"


class ContentType(str, Enum):
    """Kind of content held in an ExtractedRecord."""

    PAGE_TEXT = "page_text"
    TABLE = "table"
    CELL = "cell"
    FORMULA_ERROR = "formula_error"
    SLIDE_TEXT = "slide_text"
    SLIDE_TABLE = "slide_table"
    PLACEMARK = "placemark"
    ENGINEERING_CANDIDATE = "engineering_candidate"
    DOCUMENT_METADATA = "document_metadata"


class ExtractedRecord(BaseModel):
    """Common extraction record emitted by all format-specific extractors."""

    document_id: str
    file_name: str
    relative_path: str
    file_format: DocumentFormat
    reference: str
    content: Any
    content_type: ContentType
    extraction_method: str
    confidence: float | None = Field(
        default=None,
        description="Confidence score if reliably computable; None when unavailable.",
    )
    confidence_source: str | None = None
    document_version_hash: str | None = None
    tool_version: str | None = None
    extracted_at_utc: datetime | None = None
    extraction_status: ExtractionStatus
    source_locator: SourceLocator
    error_message: str | None = None


class DocumentExtractionSummary(BaseModel):
    """Per-document extraction status, counts, and output artifact pointer."""

    document_id: str
    file_name: str
    relative_path: str
    file_format: DocumentFormat
    category: DocumentCategory
    size_bytes: int
    file_fingerprint: str
    status: ExtractionStatus
    records_extracted: int = 0
    tables_extracted: int = 0
    engineering_candidates_extracted: int = 0
    formula_errors_detected: int = 0
    warnings: list[str] = Field(default_factory=list)
    error_message: str | None = None
    output_jsonl_path: str | None = None
    extracted_at_utc: datetime
    skipped_already_processed: bool = False


class ExtractionRunReport(BaseModel):
    """Aggregate report for an extraction pipeline run."""

    run_id: str
    datasets_dir: str
    processed_data_dir: str
    started_at_utc: datetime
    completed_at_utc: datetime
    total_documents_targeted: int
    processed_count: int
    skipped_count: int
    failed_count: int
    total_records_extracted: int
    documents: list[DocumentExtractionSummary] = Field(default_factory=list)
