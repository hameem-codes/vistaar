"""Dataset inventory API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.config import Settings, get_settings
from backend.inventory import (
    DatasetInventoryReport,
    DocumentFormat,
    scan_datasets,
)

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("", response_model=DatasetInventoryReport, summary="Discover and classify dataset files")
def get_dataset_inventory(
    doc_format: DocumentFormat | None = Query(
        default=None,
        description="Optional filter by document format (pdf, xlsx, pptx, kmz, other).",
    ),
    settings: Settings = Depends(get_settings),
) -> DatasetInventoryReport:
    """Scan the configured Datasets directory (read-only) and return file inventory."""
    report = scan_datasets(settings.resolved_datasets_dir)
    if not report.exists:
        raise HTTPException(
            status_code=404,
            detail=f"Configured datasets directory does not exist: {report.datasets_dir}",
        )

    if doc_format is not None:
        filtered = [f for f in report.files if f.format == doc_format]
        total_bytes = sum(f.size_bytes for f in filtered)
        report = report.model_copy(
            update={
                "files": filtered,
                "total_files": len(filtered),
                "total_size_bytes": total_bytes,
                "total_size_mb": round(total_bytes / (1024 * 1024), 3),
            }
        )

    return report
