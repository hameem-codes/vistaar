"""Cross-document validation rules (XD001, XD002)."""

from backend.matching.models import MatchClassification
from backend.validation.base import (
    RuleExecutionResult,
    ValidationContext,
    ValidationRule,
)
from backend.validation.models import (
    RuleMetadata,
    Severity,
    ValidationFinding,
    VerificationStatus,
)


class Xd001StructureDimensionMismatchRule(ValidationRule):
    """XD001: Flag span/dimension mismatches on deterministically matched structures."""

    metadata = RuleMetadata(
        rule_id="XD001",
        rule_name="Structure Dimension Mismatches",
        description="Checks matched structure pairs across Plan & Profile and Schedule B for conflicting span counts or span lengths.",
        severity=Severity.HIGH,
        required_inputs=["matching_report", "pp_structures", "schedule_b_structures"],
        applicable_scope="design_chainage / matched proposed structures",
        evidence_requirements=["left_dimensions", "right_dimensions", "source_documents"],
        rule_version="1.0.0",
    )

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        if context.matching_report is None:
            return RuleExecutionResult(status="skipped", skip_reason="No matching_report available.")

        pp_map = {s.structure_id: s for s in context.pp_structures}
        sb_map = {s.structure_id: s for s in context.schedule_b_structures}

        st_matches = [m for m in context.matching_report.matches if m.entity_kind == "structure"]
        if not st_matches:
            return RuleExecutionResult(status="skipped", skip_reason="No structure matches evaluated.")

        findings: list[ValidationFinding] = []
        for m in st_matches:
            if m.classification == MatchClassification.AMBIGUOUS_MATCH:
                if any("conflict" in r.lower() for r in m.ambiguity_reasons):
                    findings.append(
                        self.make_finding(
                            finding_id=f"XD001_ambig_{m.left_entity_id}",
                            verification_status=VerificationStatus.UNVERIFIED,
                            source_documents=m.left_sources + m.right_sources,
                            extracted_value=m.left_summary,
                            comparison_value=m.right_summary or m.ambiguity_reasons,
                            explanation=f"Potential dimension conflict on ambiguous structure match: {'; '.join(m.ambiguity_reasons)}.",
                            suggested_officer_action="Inspect Plan & Profile drawing and Schedule B table to confirm structure span arrangement.",
                        )
                    )
                continue

            if m.classification not in (MatchClassification.EXACT_MATCH, MatchClassification.PROBABLE_MATCH):
                continue

            left = pp_map.get(m.left_entity_id)
            right = sb_map.get(m.right_entity_id or "")
            if left is None or right is None:
                continue

            if (
                left.span_count is not None
                and right.span_count is not None
                and left.span_length_m is not None
                and right.span_length_m is not None
            ):
                if left.span_count != right.span_count or abs(left.span_length_m - right.span_length_m) >= 0.05:
                    findings.append(
                        self.make_finding(
                            finding_id=f"XD001_{left.structure_id}_{right.structure_id}",
                            verification_status=VerificationStatus.CONFIRMED,
                            source_documents=left.source_refs + right.source_refs,
                            extracted_value=left.dimensions_raw,
                            comparison_value=right.dimensions_raw,
                            explanation=(
                                f"Span dimension mismatch for {left.normalized_type} at {left.chainage.raw_value}: "
                                f"Plan & Profile='{left.dimensions_raw}' vs Schedule B='{right.dimensions_raw}'."
                            ),
                            suggested_officer_action="Reconcile span arrangement between Plan & Profile and Schedule B.",
                        )
                    )

        return RuleExecutionResult(status="executed", findings=findings)


class Xd002ProjectLengthInconsistencyRule(ValidationRule):
    """XD002: Compare design corridor length against sum of unique TCS segments."""

    metadata = RuleMetadata(
        rule_id="XD002",
        rule_name="Project Length Inconsistencies",
        description="Compares design alignment span (end - start) against the sum of unique main-carriageway TCS segment lengths.",
        severity=Severity.HIGH,
        required_inputs=["normalization_summary", "tcs_segments"],
        applicable_scope="design_chainage / main_carriageway",
        evidence_requirements=["alignment_design_length_m", "tcs_sum_length_m", "source_refs"],
        rule_version="1.0.0",
    )

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        align = context.normalization_summary.project_alignment if context.normalization_summary else None
        if align is None or align.design_length_m is None or not context.tcs_segments:
            return RuleExecutionResult(status="skipped", skip_reason="Alignment design length or TCS segments unavailable.")

        tcs_sum = sum(s.length_m for s in context.tcs_segments)
        findings: list[ValidationFinding] = []
        if tcs_sum != align.design_length_m:
            sample_refs = context.tcs_segments[0].source_refs[:2]
            findings.append(
                self.make_finding(
                    finding_id="XD002_design_vs_tcs_sum",
                    verification_status=VerificationStatus.CONFIRMED,
                    source_documents=sample_refs,
                    extracted_value=tcs_sum,
                    comparison_value=align.design_length_m,
                    explanation=f"Sum of unique TCS segments ({tcs_sum} m) differs from alignment design span ({align.design_length_m} m).",
                    suggested_officer_action="Reconcile TCS Schedule total length against design start/end chainages.",
                )
            )
        return RuleExecutionResult(status="executed", findings=findings)
