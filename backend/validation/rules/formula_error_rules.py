"""Formula error root-cause group validation rule (FE001)."""

from __future__ import annotations

from backend.inventory.models import DocumentFormat
from backend.normalization.models import DocumentReference
from backend.provenance.models import SourceLocator
from backend.validation.base import RuleExecutionResult, ValidationContext, ValidationRule
from backend.validation.config_loader import RuleConfig
from backend.validation.models import RuleMetadata, ValidationFinding, VerificationStatus


class Fe001FormulaErrorRule(ValidationRule):
    """Emit one Advisory finding per unique Excel formula-error root-cause group."""

    def __init__(self, config: RuleConfig) -> None:
        self.config = config
        self.metadata = self.build_metadata(config)

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        if not self.config.enabled:
            return RuleExecutionResult(status="skipped", skip_reason="Rule disabled in configuration.")
        if not context.formula_error_groups:
            return RuleExecutionResult(status="skipped", skip_reason="No formula-error groups available.")

        seen_ids: set[str] = set()
        findings: list[ValidationFinding] = []
        for grp in context.formula_error_groups:
            gid = str(grp.get("group_id") or "").strip()
            if not gid or gid in seen_ids:
                continue
            seen_ids.add(gid)
            workbooks = grp.get("workbooks") or []
            wb = str(workbooks[0]) if workbooks else "unknown_workbook.xlsx"
            worksheets = grp.get("worksheets") or []
            ws = str(worksheets[0]) if worksheets else None
            root_cands = grp.get("root_candidates") or []
            root_cell = str(root_cands[0]) if root_cands else None
            src_ref = DocumentReference(
                document_id=f"fe_{gid}",
                file_name=wb,
                relative_path=wb,
                file_format=DocumentFormat.XLSX,
                reference=f"group:{gid}",
                confidence=None,
                source_locator=SourceLocator(sheet=ws, cell=root_cell),
            )
            findings.append(
                self.make_finding(
                    finding_id=f"FE001_{gid}",
                    verification_status=VerificationStatus.CONFIRMED,
                    source_documents=[src_ref],
                    extracted_value={
                        "group_id": gid,
                        "group_type": grp.get("group_type"),
                        "root_candidates": root_cands,
                        "member_count": grp.get("member_count"),
                        "workbooks": workbooks,
                        "worksheets": worksheets,
                        "error_types": grp.get("error_types"),
                        "confidence_label": grp.get("confidence_label"),
                        "limitations": grp.get("limitations"),
                    },
                    comparison_value=None,
                    explanation=(
                        f"Formula-error root-cause group {gid} ({grp.get('group_type', 'unknown')}) "
                        f"affecting {grp.get('member_count', 0)} cell(s) in {wb}."
                    ),
                    suggested_officer_action=self.config.suggested_action,
                )
            )
        return RuleExecutionResult(status="executed", findings=findings)
