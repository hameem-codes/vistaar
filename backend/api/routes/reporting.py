"""Reporting, export, and Cached Demo Mode API routes."""

from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse

from backend.api.routes.projects import get_project_scoped_settings
from backend.config import Settings
from backend.reporting import (
    DemoResetResponse,
    DemoStatusResponse,
    ExportMetadata,
    SnapshotError,
    build_report_snapshot,
    generate_audit_export,
    generate_excel_export,
    generate_pdf_report,
    get_demo_status,
    reset_demo_state,
)
from backend.workbench import WorkbenchStore

router = APIRouter(tags=["reporting-and-demo"])


def _get_store(settings: Settings = Depends(get_project_scoped_settings)) -> WorkbenchStore:
    return WorkbenchStore(settings.resolved_processed_data_dir)


def _exports_dir(settings: Settings):
    return settings.resolved_processed_data_dir / "exports"


@router.post("/api/v1/reports/pdf", response_model=ExportMetadata, summary="Generate DPR validation PDF report")
def export_pdf_report(
    expected_run_id: str | None = Query(default=None),
    settings: Settings = Depends(get_project_scoped_settings),
    store: WorkbenchStore = Depends(_get_store),
) -> ExportMetadata:
    try:
        snap = build_report_snapshot(
            settings.resolved_processed_data_dir,
            store,
            demo_mode=settings.demo_mode,
            expected_run_id=expected_run_id,
        )
    except SnapshotError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    if snap.validation_run is None and not snap.findings:
        raise HTTPException(status_code=404, detail="No cached validation run or findings available to export.")
    return generate_pdf_report(snap, _exports_dir(settings))


@router.post("/api/v1/reports/excel", response_model=ExportMetadata, summary="Generate 7-sheet Excel validation workbook")
def export_excel_report(
    expected_run_id: str | None = Query(default=None),
    settings: Settings = Depends(get_project_scoped_settings),
    store: WorkbenchStore = Depends(_get_store),
) -> ExportMetadata:
    try:
        snap = build_report_snapshot(
            settings.resolved_processed_data_dir,
            store,
            demo_mode=settings.demo_mode,
            expected_run_id=expected_run_id,
        )
    except SnapshotError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    if snap.validation_run is None and not snap.findings:
        raise HTTPException(status_code=404, detail="No cached validation run or findings available to export.")
    return generate_excel_export(snap, _exports_dir(settings))


@router.post("/api/v1/reports/audit", response_model=ExportMetadata, summary="Export read-only audit trail, corrections, and decisions")
def export_audit_package(
    expected_run_id: str | None = Query(default=None),
    settings: Settings = Depends(get_project_scoped_settings),
    store: WorkbenchStore = Depends(_get_store),
) -> ExportMetadata:
    try:
        snap = build_report_snapshot(
            settings.resolved_processed_data_dir,
            store,
            demo_mode=settings.demo_mode,
            expected_run_id=expected_run_id,
        )
    except SnapshotError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    _, meta = generate_audit_export(snap, _exports_dir(settings))
    return meta


@router.get("/api/v1/demo/status", response_model=DemoStatusResponse, summary="Inspect Cached Demo Mode status and cached run timestamp")
def demo_status(
    settings: Settings = Depends(get_project_scoped_settings),
    store: WorkbenchStore = Depends(_get_store),
) -> DemoStatusResponse:
    return get_demo_status(
        settings.resolved_processed_data_dir,
        store,
        demo_mode=settings.demo_mode,
    )


@router.post("/api/v1/demo/reset", response_model=DemoResetResponse, summary="Safely reset demo officer review decisions to pending")
def demo_reset(
    settings: Settings = Depends(get_project_scoped_settings),
    store: WorkbenchStore = Depends(_get_store),
) -> DemoResetResponse:
    return reset_demo_state(settings.resolved_processed_data_dir, store)


_MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".json": "application/json",
}


@router.get("/api/v1/reports/download/{filename}", summary="Download a generated report file")
def download_report_file(
    filename: str,
    settings: Settings = Depends(get_project_scoped_settings),
) -> FileResponse:
    if not filename or "/" in filename or "\\" in filename or ".." in filename or Path(filename).name != filename:
        raise HTTPException(status_code=400, detail="Invalid report filename.")
    suffix = Path(filename).suffix.lower()
    media_type = _MEDIA_TYPES.get(suffix)
    if media_type is None:
        raise HTTPException(status_code=400, detail="Unsupported report file type.")
    exports_dir = _exports_dir(settings).resolve()
    target = (exports_dir / filename).resolve()
    if target.parent != exports_dir or not target.is_file():
        raise HTTPException(status_code=404, detail=f"Report file '{filename}' not found.")
    return FileResponse(path=target, media_type=media_type, filename=filename)
