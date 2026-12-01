"""Cached Demo Mode status and safe review-reset service."""

from datetime import datetime, timezone
from pathlib import Path

from backend.reporting.models import DemoResetResponse, DemoStatusResponse
from backend.reporting.snapshot import SnapshotError, load_validation_run_safe
from backend.workbench import WorkbenchStore


def get_demo_status(
    processed_data_dir: Path,
    store: WorkbenchStore,
    *,
    demo_mode: bool,
) -> DemoStatusResponse:
    """Inspect cached validation outputs and workbench state without reprocessing Datasets/."""
    warnings: list[str] = []
    val_run = None
    try:
        val_run = load_validation_run_safe(processed_data_dir)
    except SnapshotError as exc:
        warnings.append(str(exc))

    if val_run is None and not warnings:
        warnings.append("No cached validation_report.json found in processed_data/validation/.")

    dash = store.get_dashboard_summary()
    reviewed = dash.accepted_findings + dash.rejected_findings + dash.investigating_findings

    return DemoStatusResponse(
        demo_mode=demo_mode,
        cached_outputs_available=val_run is not None,
        validation_run_id=val_run.run_id if val_run else None,
        cached_generated_at_utc=val_run.executed_at_utc if val_run else None,
        restored_findings_count=dash.total_findings,
        pending_review_count=dash.pending_review,
        reviewed_count=reviewed,
        warnings=warnings,
    )


def reset_demo_state(
    processed_data_dir: Path,
    store: WorkbenchStore,
) -> DemoResetResponse:
    """Safely reset demo review decisions to pending without modifying Datasets/."""
    val_run = None
    try:
        val_run = load_validation_run_safe(processed_data_dir)
    except SnapshotError:
        val_run = None

    reset_cnt, aud_cnt, corr_cnt = store.reset_demo_reviews()
    return DemoResetResponse(
        reset_at_utc=datetime.now(timezone.utc),
        validation_run_id=val_run.run_id if val_run else None,
        findings_reset_count=reset_cnt,
        audit_entries_cleared=aud_cnt,
        corrections_cleared=corr_cnt,
        source_datasets_untouched=True,
    )
