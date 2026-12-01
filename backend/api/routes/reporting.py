"""Reporting, export, and Cached Demo Mode API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.config import Settings, get_settings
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


def _get_store(settings: Settings = Depends(get_settings)) -> WorkbenchStore:
    return WorkbenchStore(settings.resolved_processed_data_dir)


def _exports_dir(settings: Settings):
    return settings.resolved_processed_data_dir / "exports"


@router.post("/api/v1/reports/pdf", response_model=ExportMetadata, summary="Generate DPR validation PDF report")
def export_pdf_report(
    expected_run_id: str | None = Query(default=None),
    settings: Settings = Depends(get_settings),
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
    settings: Settings = Depends(get_settings),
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
    settings: Settings = Depends(get_settings),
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
    settings: Settings = Depends(get_settings),
    store: WorkbenchStore = Depends(_get_store),
) -> DemoStatusResponse:
    return get_demo_status(
        settings.resolved_processed_data_dir,
        store,
        demo_mode=settings.demo_mode,
    )


@router.post("/api/v1/demo/reset", response_model=DemoResetResponse, summary="Safely reset demo officer review decisions to pending")
def demo_reset(
    settings: Settings = Depends(get_settings),
    store: WorkbenchStore = Depends(_get_store),
) -> DemoResetResponse:
    return reset_demo_state(settings.resolved_processed_data_dir, store)
