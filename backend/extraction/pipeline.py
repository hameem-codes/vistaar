"""Extraction pipeline orchestrator with JSONL storage and idempotent manifest tracking."""

from datetime import datetime, timezone
import json
from pathlib import Path
from uuid import uuid4

from backend.extraction.base import (
    DocumentExtractor,
    compute_document_id,
    compute_file_fingerprint,
)
from backend.extraction.excel_extractor import ExcelExtractor
from backend.extraction.kmz_extractor import KmzExtractor
from backend.extraction.models import (
    DocumentExtractionSummary,
    ExtractionRunReport,
    ExtractionStatus,
)
from backend.extraction.pdf_extractor import PdfExtractor
from backend.extraction.pptx_extractor import PptxExtractor
from backend.inventory import (
    DatasetFileRecord,
    DocumentCategory,
    DocumentFormat,
    scan_datasets,
)


def _build_extractors(extract_pdf_tables: bool = True) -> dict[DocumentFormat, DocumentExtractor]:
    return {
        DocumentFormat.PDF: PdfExtractor(extract_tables=extract_pdf_tables),
        DocumentFormat.XLSX: ExcelExtractor(),
        DocumentFormat.PPTX: PptxExtractor(),
        DocumentFormat.KMZ: KmzExtractor(),
    }


def load_manifest(processed_data_dir: Path) -> dict[str, DocumentExtractionSummary]:
    """Load existing manifest.json if present; return empty dict otherwise."""
    manifest_path = processed_data_dir / "manifest.json"
    if not manifest_path.exists():
        return {}
    try:
        raw = json.loads(manifest_path.read_text(encoding="utf-8"))
        return {
            doc_id: DocumentExtractionSummary.model_validate(entry)
            for doc_id, entry in raw.get("documents", {}).items()
        }
    except Exception:
        return {}


def save_manifest(
    processed_data_dir: Path,
    manifest: dict[str, DocumentExtractionSummary],
) -> None:
    """Persist manifest.json atomically."""
    processed_data_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = processed_data_dir / "manifest.json"
    payload = {
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_documents": len(manifest),
        "documents": {k: v.model_dump(mode="json") for k, v in sorted(manifest.items())},
    }
    manifest_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _matches_filter(
    record: DatasetFileRecord,
    relative_paths: list[str] | None,
    categories: list[DocumentCategory] | None,
    formats: list[DocumentFormat] | None,
) -> bool:
    if relative_paths is not None and record.relative_path not in relative_paths:
        return False
    if categories is not None and record.category not in categories:
        return False
    if formats is not None and record.format not in formats:
        return False
    return True


def run_extraction_pipeline(
    datasets_dir: Path,
    processed_data_dir: Path,
    *,
    relative_paths: list[str] | None = None,
    categories: list[DocumentCategory] | None = None,
    formats: list[DocumentFormat] | None = None,
    force: bool = False,
    extract_pdf_tables: bool = True,
) -> ExtractionRunReport:
    """Discover dataset files and run format-specific extractors with provenance.

    Skips files whose fingerprint and JSONL output already exist in `manifest.json`
    unless `force=True`.
    """
    started_at = datetime.now(timezone.utc)
    run_id = f"run_{started_at.strftime('%Y%m%dT%H%M%SZ')}_{uuid4().hex[:8]}"
    resolved_datasets = datasets_dir.resolve()
    resolved_processed = processed_data_dir.resolve()
    docs_dir = resolved_processed / "documents"
    runs_dir = resolved_processed / "runs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    runs_dir.mkdir(parents=True, exist_ok=True)

    inventory = scan_datasets(resolved_datasets)
    manifest = load_manifest(resolved_processed)
    extractors = _build_extractors(extract_pdf_tables=extract_pdf_tables)

    targets = [
        rec
        for rec in inventory.files
        if _matches_filter(rec, relative_paths, categories, formats)
    ]

    summaries: list[DocumentExtractionSummary] = []
    processed_count = 0
    skipped_count = 0
    failed_count = 0
    total_records = 0

    for rec in targets:
        doc_id = compute_document_id(rec.relative_path)
        fingerprint = compute_file_fingerprint(rec, datasets_dir / rec.relative_path)
        existing = manifest.get(doc_id)

        if (
            not force
            and existing is not None
            and existing.file_fingerprint == fingerprint
            and existing.status != ExtractionStatus.ERROR
            and existing.output_jsonl_path
            and Path(existing.output_jsonl_path).exists()
        ):
            skipped = existing.model_copy(update={"skipped_already_processed": True})
            summaries.append(skipped)
            skipped_count += 1
            total_records += skipped.records_extracted
            continue

        extractor = extractors.get(rec.format)
        if extractor is None:
            summary = DocumentExtractionSummary(
                document_id=doc_id,
                file_name=rec.file_name,
                relative_path=rec.relative_path,
                file_format=rec.format,
                category=rec.category,
                size_bytes=rec.size_bytes,
                file_fingerprint=fingerprint,
                status=ExtractionStatus.SKIPPED,
                warnings=[f"No extractor registered for format '{rec.format.value}'."],
                extracted_at_utc=datetime.now(timezone.utc),
            )
            summaries.append(summary)
            manifest[doc_id] = summary
            skipped_count += 1
            continue

        source_path = resolved_datasets / rec.relative_path
        result = extractor.extract(source_path, rec, doc_id)
        now_utc = datetime.now(timezone.utc)

        jsonl_path = docs_dir / f"{doc_id}.jsonl"
        with jsonl_path.open("w", encoding="utf-8") as fh:
            for item in result.records:
                if item.document_version_hash is None:
                    item.document_version_hash = fingerprint
                if item.extracted_at_utc is None:
                    item.extracted_at_utc = now_utc
                fh.write(json.dumps(item.model_dump(mode="json"), ensure_ascii=False) + "\n")

        summary = DocumentExtractionSummary(
            document_id=doc_id,
            file_name=rec.file_name,
            relative_path=rec.relative_path,
            file_format=rec.format,
            category=rec.category,
            size_bytes=rec.size_bytes,
            file_fingerprint=fingerprint,
            status=result.status,
            records_extracted=len(result.records),
            tables_extracted=result.tables_extracted,
            engineering_candidates_extracted=result.engineering_candidates_extracted,
            formula_errors_detected=result.formula_errors_detected,
            warnings=result.warnings,
            error_message=result.error_message,
            output_jsonl_path=str(jsonl_path),
            extracted_at_utc=datetime.now(timezone.utc),
            skipped_already_processed=False,
        )
        summaries.append(summary)
        manifest[doc_id] = summary
        total_records += len(result.records)

        if result.status == ExtractionStatus.ERROR:
            failed_count += 1
        else:
            processed_count += 1

    save_manifest(resolved_processed, manifest)

    completed_at = datetime.now(timezone.utc)
    report = ExtractionRunReport(
        run_id=run_id,
        datasets_dir=str(resolved_datasets),
        processed_data_dir=str(resolved_processed),
        started_at_utc=started_at,
        completed_at_utc=completed_at,
        total_documents_targeted=len(targets),
        processed_count=processed_count,
        skipped_count=skipped_count,
        failed_count=failed_count,
        total_records_extracted=total_records,
        documents=summaries,
    )

    run_file = runs_dir / f"{run_id}.json"
    run_file.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    (resolved_processed / "latest_summary.json").write_text(
        report.model_dump_json(indent=2), encoding="utf-8"
    )
    return report
