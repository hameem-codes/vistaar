"""Consistent snapshot builder for reporting, audit exports, and demo mode."""

import json
from pathlib import Path

from backend.normalization.models import NormalizationSummary
from backend.reporting.models import ReportSnapshot
from backend.validation.models import ValidationRunReport
from backend.workbench import WorkbenchStore


class SnapshotError(RuntimeError):
    """Raised when cached processed outputs are missing or corrupted."""


def load_validation_run_safe(processed_data_dir: Path) -> ValidationRunReport | None:
    """Load validation_report.json safely, raising SnapshotError if corrupted."""
    report_path = processed_data_dir.resolve() / "validation" / "validation_report.json"
    if not report_path.exists():
        return None
    try:
        return ValidationRunReport.model_validate_json(report_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise SnapshotError(f"Corrupted validation_report.json: {exc}") from exc


def build_report_snapshot(
    processed_data_dir: Path,
    store: WorkbenchStore,
    *,
    demo_mode: bool = False,
    expected_run_id: str | None = None,
) -> ReportSnapshot:
    """Assemble a consistent point-in-time snapshot for exports.

    Verifies that `expected_run_id` (if provided) matches the cached
    validation_report.json to avoid silently mixing runs.
    """
    resolved = processed_data_dir.resolve()
    val_run = load_validation_run_safe(resolved)
    if expected_run_id is not None and val_run is not None and val_run.run_id != expected_run_id:
        raise SnapshotError(
            f"Validation run mismatch: requested '{expected_run_id}', "
            f"but cached report is '{val_run.run_id}'."
        )

    project_name = "NH-753B (GJ/MH Border – Sagbara – Dediapada – Netrang)"
    norm_path = resolved / "normalized" / "summary.json"
    if norm_path.exists():
        try:
            norm = NormalizationSummary.model_validate_json(norm_path.read_text(encoding="utf-8"))
            project_name = f"{norm.project_alignment.highway_number} — {norm.project_alignment.project_name}"
        except Exception:
            pass

    findings = store.list_findings()
    dashboard = store.get_dashboard_summary()
    audit_history = store.get_all_audit_entries()
    corrections = store.get_all_corrections()

    return ReportSnapshot(
        validation_run=val_run,
        rule_summaries=val_run.rule_summaries if val_run else [],
        findings=findings,
        audit_history=audit_history,
        corrections=corrections,
        dashboard=dashboard,
        project_name=project_name,
        demo_mode_active=demo_mode,
    )
