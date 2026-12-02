"""Extraction pipeline API routes."""

import json
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.config import Settings, get_settings
from backend.extraction import (
    DocumentExtractionSummary,
    ExtractionRunReport,
    load_manifest,
    run_extraction_pipeline,
)
from backend.extraction.base import compute_document_id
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


@router.get("/preview", summary="Preview first extracted records for a document")
def get_document_preview(
    document_id: str | None = Query(default=None, description="Deterministic document ID from extraction manifest"),
    relative_path: str | None = Query(default=None, description="Relative path of the document inside Datasets/"),
    limit: int = Query(default=5, ge=1, le=20),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    """Return a lightweight preview from processed_data/documents/<doc_id>.jsonl."""
    if not document_id and not relative_path:
        raise HTTPException(status_code=400, detail="Provide either document_id or relative_path.")
    doc_id = document_id or compute_document_id(relative_path or "")
    manifest = load_manifest(settings.resolved_processed_data_dir)
    summary = manifest.get(doc_id)
    if summary is None or not summary.output_jsonl_path:
        raise HTTPException(status_code=404, detail="Document has not been extracted yet.")

    jsonl_path = Path(summary.output_jsonl_path)
    if not jsonl_path.exists():
        raise HTTPException(status_code=404, detail="Extracted JSONL file not found.")

    samples: list[dict[str, object]] = []
    with jsonl_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            if rec.get("content_type") == "document_metadata":
                continue
            content = rec.get("content")
            if isinstance(content, str) and len(content) > 600:
                content = content[:600] + "..."
            samples.append({
                "reference": rec.get("reference"),
                "content_type": rec.get("content_type"),
                "status": rec.get("extraction_status"),
                "content": content,
            })
            if len(samples) >= limit:
                break

    return {
        "document_id": doc_id,
        "file_name": summary.file_name,
        "status": summary.status.value,
        "samples": samples,
    }
