"""Pydantic models for PDF/Excel/Audit exports and Cached Demo Mode."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field

from backend.validation.models import (
    RuleExecutionSummary,
    ValidationRunReport,
)
from backend.workbench.models import (
    AuditEntry,
    DashboardSummary,
    FindingDetailResponse,
    ManualCorrectionRecord,
)


class ExportMetadata(BaseModel):
    """Metadata returned when generating a PDF, Excel, or Audit export."""

    export_type: str
    file_path: str
    file_size_bytes: int
    generated_at_utc: datetime
    validation_run_id: str | None = None
    total_findings_included: int = 0
    demo_mode_active: bool = False
    cached_data_timestamp_utc: datetime | None = None


class AuditExportPackage(BaseModel):
    """Read-only snapshot of review decisions, corrections, and append-only audit history."""

    exported_at_utc: datetime
    project_id: str | None = None
    project_name: str = "NH-753B (GJ/MH Border – Sagbara – Dediapada – Netrang)"
    validation_run_id: str | None = None
    dashboard_summary: DashboardSummary
    inventory_summary: dict[str, Any] = Field(default_factory=dict)
    extraction_summary: dict[str, Any] = Field(default_factory=dict)
    rule_summaries: list[RuleExecutionSummary] = Field(default_factory=list)
    findings_decisions: list[FindingDetailResponse] = Field(default_factory=list)
    formula_error_groups: list[dict[str, Any]] = Field(default_factory=list)
    formula_error_review_history: list[dict[str, Any]] = Field(default_factory=list)
    manual_corrections: list[ManualCorrectionRecord] = Field(default_factory=list)
    audit_history: list[AuditEntry] = Field(default_factory=list)


class DemoStatusResponse(BaseModel):
    """Status of Cached Demo Mode and restored processed outputs."""

    demo_mode: bool
    cached_outputs_available: bool
    validation_run_id: str | None = None
    cached_generated_at_utc: datetime | None = None
    restored_findings_count: int = 0
    pending_review_count: int = 0
    reviewed_count: int = 0
    warnings: list[str] = Field(default_factory=list)


class DemoResetResponse(BaseModel):
    """Result of safely resetting demo review decisions without touching Datasets/."""

    reset_at_utc: datetime
    validation_run_id: str | None = None
    findings_reset_count: int
    audit_entries_cleared: int
    corrections_cleared: int
    source_datasets_untouched: bool = True


class ReportSnapshot(BaseModel):
    """Consistent, point-in-time snapshot assembled for PDF/Excel/Audit exports."""

    validation_run: ValidationRunReport | None = None
    rule_summaries: list[RuleExecutionSummary] = Field(default_factory=list)
    findings: list[FindingDetailResponse] = Field(default_factory=list)
    audit_history: list[AuditEntry] = Field(default_factory=list)
    corrections: list[ManualCorrectionRecord] = Field(default_factory=list)
    dashboard: DashboardSummary
    project_id: str | None = None
    project_name: str = "NH-753B (GJ/MH Border – Sagbara – Dediapada – Netrang)"
    demo_mode_active: bool = False
    inventory_summary: dict[str, Any] = Field(default_factory=dict)
    extraction_summary: dict[str, Any] = Field(default_factory=dict)
    formula_error_groups: list[dict[str, Any]] = Field(default_factory=list)
    formula_error_review_history: list[dict[str, Any]] = Field(default_factory=list)
