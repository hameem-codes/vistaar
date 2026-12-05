"""Dataset inventory API routes."""

from datetime import datetime, timezone
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse

from backend.api.routes.projects import get_project_scoped_settings
from backend.config import Settings
from backend.inventory import (
    DatasetInventoryReport,
    DocumentFormat,
    scan_datasets,
)

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])

ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".xlsx", ".pptx", ".kmz"}


def _safe_resolve_file(relative_path: str, settings: Settings) -> Path:
    """Resolve a relative_path safely within Datasets/ or processed_data/uploads/."""
    if not relative_path or not relative_path.strip():
        raise HTTPException(status_code=400, detail="Invalid file path.")

    normalized = relative_path.strip().replace("\\", "/")
    # Reject POSIX absolute paths, UNC paths (//server/share), and Windows drive-qualified paths (C:/...)
    if normalized.startswith("/") or (
        len(normalized) >= 2 and normalized[0].isalpha() and normalized[1] == ":"
    ):
        raise HTTPException(status_code=400, detail="Invalid file path.")

    try:
        if normalized.startswith("uploads/"):
            base_dir = (settings.resolved_processed_data_dir / "uploads").resolve()
            sub = normalized[len("uploads/"):]
        else:
            base_dir = settings.resolved_datasets_dir.resolve()
            sub = normalized

        target = (base_dir / sub).resolve()
    except (OSError, RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Invalid file path.") from exc

    if not target.is_relative_to(base_dir):
        raise HTTPException(status_code=400, detail="Invalid file path.")
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Document file not found.")
    return target


@router.get("", response_model=DatasetInventoryReport, summary="Discover and classify dataset files")
def get_dataset_inventory(
    doc_format: DocumentFormat | None = Query(
        default=None,
        description="Optional filter by document format (pdf, xlsx, pptx, kmz, other).",
    ),
    settings: Settings = Depends(get_project_scoped_settings),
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


@router.get("/file", summary="Serve a dataset or uploaded document file inline for preview")
def get_inventory_file(
    relative_path: str = Query(..., description="Relative path inside Datasets/ or uploads/"),
    settings: Settings = Depends(get_project_scoped_settings),
) -> FileResponse:
    """Serve a read-only document file for inline browser preview (e.g., PDF)."""
    target = _safe_resolve_file(relative_path, settings)
    ext = target.suffix.lower()
    media_type = "application/pdf" if ext == ".pdf" else "application/octet-stream"
    return FileResponse(
        path=target,
        media_type=media_type,
        headers={"Content-Disposition": f'inline; filename="{target.name}"'},
    )


@router.get("/uploads", summary="List uploaded documents stored separately from protected Datasets/")
def list_uploaded_documents(
    settings: Settings = Depends(get_project_scoped_settings),
) -> dict[str, object]:
    """Return uploaded documents stored in processed_data/uploads/."""
    uploads_dir = settings.resolved_processed_data_dir / "uploads"
    if not uploads_dir.exists():
        return {"files": []}

    items: list[dict[str, object]] = []
    for path in sorted(uploads_dir.iterdir()):
        if not path.is_file():
            continue
        ext = path.suffix.lower()
        fmt = ext.lstrip(".") if ext in ALLOWED_UPLOAD_EXTENSIONS else "other"
        stat = path.stat()
        items.append({
            "file_name": path.name,
            "relative_path": f"uploads/{path.name}",
            "folder_group": "Uploaded Documents",
            "extension": ext,
            "format": fmt,
            "category": "other",
            "size_bytes": stat.st_size,
            "size_mb": round(stat.st_size / (1024 * 1024), 3),
            "modified_at_utc": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
            "processing_status": "uploaded",
            "source": "upload",
        })
    return {"files": items}


@router.post("/upload", summary="Upload a new document to processed_data/uploads/ without modifying Datasets/")
async def upload_document(
    request: Request,
    filename: str = Query(..., description="Original filename"),
    settings: Settings = Depends(get_project_scoped_settings),
) -> dict[str, object]:
    """Store an uploaded document in processed_data/uploads/ (Datasets/ remains read-only)."""
    safe_name = Path(filename).name
    if not safe_name:
        raise HTTPException(status_code=400, detail="Invalid filename.")
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format '{ext}'. Supported: PDF, XLSX, PPTX, KMZ.",
        )

    body = await request.body()
    if not body:
        raise HTTPException(status_code=400, detail="Empty file payload.")

    uploads_dir = settings.resolved_processed_data_dir / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    target = (uploads_dir / safe_name).resolve()
    if not str(target).startswith(str(uploads_dir.resolve())):
        raise HTTPException(status_code=400, detail="Invalid filename.")

    target.write_bytes(body)
    size_bytes = len(body)
    return {
        "file_name": safe_name,
        "relative_path": f"uploads/{safe_name}",
        "folder_group": "Uploaded Documents",
        "extension": ext,
        "format": ext.lstrip("."),
        "category": "other",
        "size_bytes": size_bytes,
        "size_mb": round(size_bytes / (1024 * 1024), 3),
        "modified_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "processing_status": "uploaded",
        "source": "upload",
    }
