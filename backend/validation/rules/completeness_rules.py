"""Completeness validation rules (CP001)."""

from backend.extraction.models import ExtractionStatus
from backend.validation.base import (
    RuleExecutionResult,
    ValidationContext,
    ValidationRule,
)
from backend.validation.config_loader import RuleConfig
from backend.validation.models import (
    RuleMetadata,
    Severity,
    ValidationFinding,
    VerificationStatus,
)

_EXPECTED_DPR_CATEGORIES = {
    "tcs_schedule",
    "typical_cross_section",
    "plan_and_profile",
    "technical_schedule",
    "alignment_kmz",
    "cost_estimate",
}


class Cp001MissingScheduleDrawingRefsRule(ValidationRule):
    """CP001: Check presence of required DPR categories and Schedule B vs TCS Schedule consistency."""

    def __init__(self, config: RuleConfig | None = None) -> None:
        cfg = self.init_from_config("CP001", config)
        if "expected_dpr_categories" not in cfg.parameters or not cfg.parameters["expected_dpr_categories"]:
            raise ValueError("CP001 RuleConfig must define non-empty parameters.expected_dpr_categories.")
        self.expected_categories = set(cfg.parameters["expected_dpr_categories"])

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        if not self.config.enabled:
            return RuleExecutionResult(status="skipped", skip_reason="Rule disabled in configuration.")
        if not context.document_manifest:
            return RuleExecutionResult(status="skipped", skip_reason="No document extraction manifest available.")

        findings: list[ValidationFinding] = []
        present_cats: set[str] = set()
        for meta in context.document_manifest.values():
            cat = meta.category.value if hasattr(meta.category, "value") else str(meta.category)
            present_cats.add(cat)
            status = meta.status.value if hasattr(meta.status, "value") else str(meta.status)
            if status == ExtractionStatus.ERROR.value:
                findings.append(
                    self.make_finding(
                        finding_id=f"CP001_err_{meta.document_id}",
                        verification_status=VerificationStatus.UNVERIFIED,
                        source_documents=[],
                        extracted_value={"file_name": meta.file_name, "error": meta.error_message},
                        comparison_value="successful extraction",
                        explanation=f"Document '{meta.file_name}' failed extraction ({meta.error_message}); completeness cannot be confirmed.",
                        suggested_officer_action="Inspect source file integrity before treating missing references as confirmed.",
                    )
                )

        missing_cats = sorted(self.expected_categories - present_cats)
        for cat in missing_cats:
            findings.append(
                self.make_finding(
                    finding_id=f"CP001_missing_{cat}",
                    verification_status=VerificationStatus.UNVERIFIED,
                    source_documents=[],
                    extracted_value=None,
                    comparison_value=cat,
                    explanation=f"Expected DPR document category '{cat}' was not found in the extracted manifest.",
                    suggested_officer_action=f"Verify whether '{cat}' deliverable is included in the submission package.",
                )
            )

        for seg in context.tcs_segments:
            if not seg.is_duplicate_representation:
                findings.append(
                    self.make_finding(
                        finding_id=f"CP001_tcs_single_{seg.segment_id}",
                        verification_status=VerificationStatus.CONFIRMED,
                        source_documents=seg.source_refs,
                        extracted_value=seg.tcs_reference,
                        comparison_value="Present in both TCS Schedule and Schedule B",
                        explanation=f"TCS segment {seg.start_chainage.raw_value}–{seg.end_chainage.raw_value} ({seg.tcs_reference}) is present in only one source.",
                        suggested_officer_action="Cross-check TCS Schedule and Schedule B for missing segment.",
                    )
                )

        return RuleExecutionResult(status="executed", findings=findings)
