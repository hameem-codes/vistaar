"""Read-only dataset discovery and classification scanner.

Walks the configured `Datasets` directory without modifying, renaming,
moving, or duplicating any files, and records filesystem metadata plus
preliminary format/category classification.
"""

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from backend.inventory.models import (
    DatasetFileRecord,
    DatasetInventoryReport,
    DocumentCategory,
    DocumentFormat,
    ProcessingStatus,
)

SUPPORTED_FORMAT_MAP: dict[str, DocumentFormat] = {
    ".pdf": DocumentFormat.PDF,
    ".xlsx": DocumentFormat.XLSX,
    ".pptx": DocumentFormat.PPTX,
    ".kmz": DocumentFormat.KMZ,
}

_CATEGORY_RULES: list[tuple[tuple[str, ...], DocumentFormat, DocumentCategory]] = [
    (("cost estimate",), DocumentFormat.XLSX, DocumentCategory.COST_ESTIMATE),
    (("patsc ppt",), DocumentFormat.PPTX, DocumentCategory.PRESENTATION),
    (("curve report",), DocumentFormat.XLSX, DocumentCategory.CURVE_REPORT),
    (("road furniture",), DocumentFormat.PDF, DocumentCategory.ROAD_FURNITURE_DRAWING),
    (("plan & profile", "plan and profile"), DocumentFormat.PDF, DocumentCategory.PLAN_AND_PROFILE),
    (("alignment",), DocumentFormat.KMZ, DocumentCategory.ALIGNMENT_KMZ),
    (("pavement design",), DocumentFormat.PDF, DocumentCategory.PAVEMENT_DESIGN_REPORT),
    (("traffic survey",), DocumentFormat.PDF, DocumentCategory.TRAFFIC_SURVEY_REPORT),
    (("draft dpr", "dpr"), DocumentFormat.PDF, DocumentCategory.DPR_REPORT),
    (("schedule a", "schedule b", "schedule c", "schedule d"), DocumentFormat.PDF, DocumentCategory.TECHNICAL_SCHEDULE),
    (("tcs schedule",), DocumentFormat.PDF, DocumentCategory.TCS_SCHEDULE),
    (("tcs", "typical cross section"), DocumentFormat.PDF, DocumentCategory.TYPICAL_CROSS_SECTION),
]


def detect_format(extension: str) -> DocumentFormat:
    """Map a lowercase file extension to a DocumentFormat."""
    return SUPPORTED_FORMAT_MAP.get(extension.lower(), DocumentFormat.OTHER)


def classify_document(relative_path: str, doc_format: DocumentFormat) -> DocumentCategory:
    """Classify a document by its relative path and detected format."""
    lowered = relative_path.lower()
    for keywords, expected_format, category in _CATEGORY_RULES:
        if doc_format == expected_format and any(kw in lowered for kw in keywords):
            return category
    return DocumentCategory.UNCLASSIFIED


def scan_datasets(datasets_dir: Path) -> DatasetInventoryReport:
    """Scan `datasets_dir` recursively and return a DatasetInventoryReport.

    Raises FileNotFoundError only if callers require strict existence; by default
    returns an empty report with `exists=False` when the directory is missing.
    """
    scanned_at = datetime.now(timezone.utc)
    resolved = datasets_dir.resolve()

    if not resolved.exists() or not resolved.is_dir():
        return DatasetInventoryReport(
            datasets_dir=str(resolved),
            exists=False,
            scanned_at_utc=scanned_at,
            total_files=0,
            total_size_bytes=0,
            total_size_mb=0.0,
        )

    records: list[DatasetFileRecord] = []
    for path in sorted(resolved.rglob("*")):
        if not path.is_file():
            continue

        stat = path.stat()
        rel_path = path.relative_to(resolved).as_posix()
        folder_group = rel_path.split("/", 1)[0] if "/" in rel_path else "."
        ext = path.suffix.lower()
        doc_format = detect_format(ext)
        category = classify_document(rel_path, doc_format)
        modified_at = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)

        records.append(
            DatasetFileRecord(
                file_name=path.name,
                relative_path=rel_path,
                folder_group=folder_group,
                extension=ext,
                format=doc_format,
                category=category,
                size_bytes=stat.st_size,
                size_mb=round(stat.st_size / (1024 * 1024), 3),
                modified_at_utc=modified_at,
                processing_status=ProcessingStatus.DISCOVERED,
            )
        )

    total_bytes = sum(r.size_bytes for r in records)
    format_counts = dict(sorted(Counter(r.format.value for r in records).items()))
    category_counts = dict(sorted(Counter(r.category.value for r in records).items()))
    status_counts = dict(sorted(Counter(r.processing_status.value for r in records).items()))

    return DatasetInventoryReport(
        datasets_dir=str(resolved),
        exists=True,
        scanned_at_utc=scanned_at,
        total_files=len(records),
        total_size_bytes=total_bytes,
        total_size_mb=round(total_bytes / (1024 * 1024), 3),
        counts_by_format=format_counts,
        counts_by_category=category_counts,
        counts_by_status=status_counts,
        files=records,
    )
