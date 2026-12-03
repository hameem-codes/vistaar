"""Extraction pipeline API routes."""

import json
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.api.routes.projects import get_project_scoped_settings
from backend.config import Settings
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
    settings: Settings = Depends(get_project_scoped_settings),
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
    settings: Settings = Depends(get_project_scoped_settings),
) -> list[DocumentExtractionSummary]:
    """Return all document extraction summaries recorded in processed_data/manifest.json."""
    manifest = load_manifest(settings.resolved_processed_data_dir)
    return list(manifest.values())


@router.get("/preview", summary="Preview first extracted records for a document")
def get_document_preview(
    document_id: str | None = Query(default=None, description="Deterministic document ID from extraction manifest"),
    relative_path: str | None = Query(default=None, description="Relative path of the document inside Datasets/"),
    limit: int = Query(default=5, ge=1, le=20),
    settings: Settings = Depends(get_project_scoped_settings),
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


@router.get("/summary", summary="Aggregate extraction summary across processed documents")
def get_extraction_summary(
    settings: Settings = Depends(get_project_scoped_settings),
) -> dict[str, object]:
    """Return real aggregate counts from manifest.json and normalized/matching outputs."""
    proc = settings.resolved_processed_data_dir
    manifest = load_manifest(proc)

    total_tables = sum(m.tables_extracted for m in manifest.values())
    total_formula_errors = sum(m.formula_errors_detected for m in manifest.values())
    total_records = sum(m.records_extracted for m in manifest.values())

    norm_dir = proc / "normalized"
    tcs_count = 0
    struct_count = 0
    boq_count = 0
    ambig_count = 0

    summary_path = norm_dir / "summary.json"
    if summary_path.exists():
        try:
            ns = json.loads(summary_path.read_text(encoding="utf-8"))
            tcs_count = ns.get("tcs_segments_unique_count", 0)
            struct_count = ns.get("structures_unique_count", 0)
            boq_count = ns.get("boq_items_count", 0)
            ambig_count = ns.get("ambiguous_context_count", 0)
        except Exception:
            pass

    match_path = norm_dir / "matching_report.json"
    if match_path.exists():
        try:
            mr = json.loads(match_path.read_text(encoding="utf-8"))
            ambig_count += mr.get("counts_by_classification", {}).get("ambiguous_match", 0)
        except Exception:
            pass

    return {
        "total_documents": len(manifest),
        "total_records": total_records,
        "total_tables": total_tables,
        "chainage_records": tcs_count,
        "structures": struct_count,
        "boq_items": boq_count,
        "extraction_errors": total_formula_errors,
        "ambiguous_records": ambig_count,
    }


@router.get("/records", summary="Query extracted records by document_id and content_type")
def get_extraction_records(
    document_id: str | None = Query(default=None),
    content_type: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    settings: Settings = Depends(get_project_scoped_settings),
) -> dict[str, object]:
    """Read extracted JSONL records for the Extraction tab without modifying Datasets/."""
    manifest = load_manifest(settings.resolved_processed_data_dir)
    targets = [manifest[document_id]] if (document_id and document_id in manifest) else list(manifest.values())

    items: list[dict[str, object]] = []
    for meta in targets:
        if not meta.output_jsonl_path:
            continue
        p = Path(meta.output_jsonl_path)
        if not p.exists():
            continue
        with p.open("r", encoding="utf-8") as fh:
            for line in fh:
                rec = json.loads(line)
                if content_type and rec.get("content_type") != content_type:
                    continue
                if rec.get("content_type") == "document_metadata":
                    continue
                items.append(rec)
                if len(items) >= limit:
                    return {"count": len(items), "items": items}

    return {"count": len(items), "items": items}
