"""Extraction pipeline API routes."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.config import Settings, get_settings
from backend.extraction import (
    DocumentExtractionSummary,
    ExtractionRunReport,
    load_manifest,
    run_extraction_pipeline,
)
from backend.inventory import DocumentCategory, DocumentFormat

router = APIRouter(prefix="/api/v1/extraction", tags=["extraction"])


class ExtractionRunRequest(BaseModel):
    """Parameters for triggering a document extraction run."""

    relative_paths: list[str] | None = Field(
        default=None,
        description="Optional list of relative paths inside Datasets to extract.",
    )
    categories: list[DocumentCategory] | None = Field(
        default=None,
        description="Optional list of document categories to extract.",
    )
    formats: list[DocumentFormat] | None = Field(
        default=None,
        description="Optional list of document formats to extract.",
    )
    force: bool = Field(
        default=False,
        description="If True, re-extract even if fingerprint matches processed_data/manifest.json.",
    )
    extract_pdf_tables: bool = Field(
        default=True,
        description="Extract tables on non-CAD PDF pages using PyMuPDF.",
    )


@router.post("/run", response_model=ExtractionRunReport, summary="Run document extraction pipeline")
def trigger_extraction(
    request: ExtractionRunRequest,
    settings: Settings = Depends(get_settings),
) -> ExtractionRunReport:
    """Execute read-only extraction on targeted dataset files and store JSONL outputs."""
    return run_extraction_pipeline(
        datasets_dir=settings.resolved_datasets_dir,
        processed_data_dir=settings.resolved_processed_data_dir,
        relative_paths=request.relative_paths,
        categories=request.categories,
        formats=request.formats,
        force=request.force,
        extract_pdf_tables=request.extract_pdf_tables,
    )


@router.get("/status", response_model=list[DocumentExtractionSummary], summary="List processed document manifest")
def get_extraction_status(
    settings: Settings = Depends(get_settings),
) -> list[DocumentExtractionSummary]:
    """Return all document extraction summaries recorded in processed_data/manifest.json."""
    manifest = load_manifest(settings.resolved_processed_data_dir)
    return list(manifest.values())
