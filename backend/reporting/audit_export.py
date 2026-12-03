"""Read-only audit export service (decisions, corrections, and audit history)."""

from datetime import datetime, timezone
from pathlib import Path

from backend.reporting.models import (
    AuditExportPackage,
    ExportMetadata,
    ReportSnapshot,
)


def generate_audit_export(snapshot: ReportSnapshot, output_dir: Path) -> tuple[AuditExportPackage, ExportMetadata]:
    """Export officer decisions, manual corrections, and audit history without mutating DB."""
    out_dir = output_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    run_id = snapshot.validation_run.run_id if snapshot.validation_run else "no_run"
    audit_path = out_dir / f"vistaar_audit_export_{run_id}.json"
    now_utc = datetime.now(timezone.utc)

    package = AuditExportPackage(
        exported_at_utc=now_utc,
        project_id=snapshot.project_id,
        project_name=snapshot.project_name,
        validation_run_id=run_id,
        dashboard_summary=snapshot.dashboard,
        inventory_summary=snapshot.inventory_summary,
        extraction_summary=snapshot.extraction_summary,
        rule_summaries=snapshot.rule_summaries,
        findings_decisions=snapshot.findings,
        formula_error_groups=snapshot.formula_error_groups,
        formula_error_review_history=snapshot.formula_error_review_history,
        manual_corrections=snapshot.corrections,
        audit_history=snapshot.audit_history,
    )
    audit_path.write_text(package.model_dump_json(indent=2), encoding="utf-8")

    meta = ExportMetadata(
        export_type="audit_json",
        file_path=str(audit_path),
        file_size_bytes=audit_path.stat().st_size,
        generated_at_utc=now_utc,
        validation_run_id=run_id,
        total_findings_included=len(snapshot.findings),
        demo_mode_active=snapshot.demo_mode_active,
        cached_data_timestamp_utc=snapshot.validation_run.executed_at_utc if snapshot.validation_run else None,
    )
    return package, meta
