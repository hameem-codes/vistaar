"""Validation engine API routes."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.api.routes.projects import get_project_scoped_settings
from backend.config import Settings
from backend.validation import (
    RuleMetadata,
    ValidationRunReport,
    build_default_registry,
    run_validation_engine,
)
from backend.workbench import WorkbenchStore

router = APIRouter(prefix="/api/v1/validation", tags=["validation"])


class ValidationRunRequest(BaseModel):
    """Parameters for triggering a deterministic validation run."""

    enabled_rule_ids: list[str] | None = Field(
        default=None,
        description="Optional subset of rule IDs to execute (runs all registered rules if omitted).",
    )


@router.get("/rules", response_model=list[RuleMetadata], summary="List registered validation rules")
def list_validation_rules() -> list[RuleMetadata]:
    """Return metadata for all registered deterministic validation rules."""
    return [r.metadata for r in build_default_registry().list_rules()]


@router.get("/latest", response_model=ValidationRunReport | None, summary="Get latest cached validation run report")
def get_latest_validation_report(
    settings: Settings = Depends(get_project_scoped_settings),
) -> ValidationRunReport | None:
    """Return the latest persisted validation_report.json without re-running rules."""
    report_path = settings.resolved_processed_data_dir / "validation" / "validation_report.json"
    if not report_path.exists():
        return None
    return ValidationRunReport.model_validate_json(report_path.read_text(encoding="utf-8"))


@router.post("/run", response_model=ValidationRunReport, summary="Run deterministic validation rules")
def trigger_validation_run(
    request: ValidationRunRequest,
    settings: Settings = Depends(get_project_scoped_settings),
) -> ValidationRunReport:
    """Execute deterministic validation rules on normalized Phase 3 artifacts."""
    report = run_validation_engine(
        settings.resolved_processed_data_dir,
        enabled_rule_ids=request.enabled_rule_ids,
    )
    WorkbenchStore(settings.resolved_processed_data_dir).sync_validation_report(report)
    return report
