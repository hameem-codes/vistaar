"""IRC standards compliance rule (IRC001)."""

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

# DPR-derived provisional thresholds from Schedule D (p.2: IRC:SP:84-2019) & Schedule B (p.7 Table 1).
# Clause number and thresholds have NOT been independently verified against the IRC:SP:84-2019 standard PDF.
# VUP >= 20.00 m horizontal clearance; LVUP >= 12.00 m; SVUP >= 7.00 m.
_IRC_SP_84_2019_MIN_HORIZONTAL_CLEARANCE_M: dict[str, float] = {
    "VUP": 20.0,
    "LVUP": 12.0,
    "SVUP": 7.0,
}


class Irc001UnderpassHorizontalClearanceRule(ValidationRule):
    """IRC001: Provisional check of proposed VUP/LVUP/SVUP clear spans against DPR-cited IRC:SP:84-2019 minimums."""

    metadata = RuleMetadata(
        rule_id="IRC001",
        rule_name="IRC:SP:84-2019 Underpass Horizontal Clearance",
        description=(
            "Provisional check of proposed VUP (>= 20.0 m), LVUP (>= 12.0 m), and SVUP (>= 7.0 m) "
            "horizontal clear spans using thresholds cited in DPR Schedule D (p.2) and Schedule B (p.7 Table 1). "
            "Clause number and thresholds are not independently verified against the IRC:SP:84-2019 standard."
        ),
        severity=Severity.HIGH,
        required_inputs=["pp_structures", "schedule_b_structures"],
        applicable_scope="proposed VUP / LVUP / SVUP structures (DESIGN chainage)",
        evidence_requirements=["normalized_type", "span_length_m", "source_refs"],
        rule_version="1.0.0",
        standard_reference="IRC:SP:84-2019",
        clause_number="Not independently verified",
        standards_verification_status="Provisional / Unverified",
    )

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        candidates = [
            st for st in (context.pp_structures + context.schedule_b_structures)
            if st.normalized_type in _IRC_SP_84_2019_MIN_HORIZONTAL_CLEARANCE_M
            and st.span_length_m is not None
        ]
        if not candidates:
            return RuleExecutionResult(
                status="skipped",
                skip_reason="No proposed VUP/LVUP/SVUP structures with explicit span_length_m available.",
            )

        findings: list[ValidationFinding] = []
        for st in candidates:
            min_req = _IRC_SP_84_2019_MIN_HORIZONTAL_CLEARANCE_M[st.normalized_type]
            total_clear = (st.span_count or 1) * st.span_length_m
            if total_clear < min_req:
                findings.append(
                    self.make_finding(
                        finding_id=f"IRC001_{st.structure_id}",
                        verification_status=VerificationStatus.UNVERIFIED,
                        source_documents=st.source_refs,
                        extracted_value={
                            "structure_type": st.normalized_type,
                            "chainage": st.chainage.raw_value,
                            "dimensions_raw": st.dimensions_raw,
                            "total_clear_span_m": total_clear,
                        },
                        comparison_value={
                            "standard": "IRC:SP:84-2019",
                            "clause": "Not independently verified",
                            "verification_status": "Provisional / Unverified",
                            "dpr_source_reference": "Schedule D p.2 & Schedule B p.7 Table 1",
                            "min_horizontal_clearance_m": min_req,
                        },
                        explanation=(
                            f"{st.normalized_type} at {st.chainage.raw_value} has clear span {total_clear} m "
                            f"('{st.dimensions_raw}'), below the provisional {min_req} m threshold cited in "
                            "DPR Schedule D p.2 & Schedule B p.7 (IRC:SP:84-2019 clause not independently verified)."
                        ),
                        suggested_officer_action="Verify whether structure is misclassified (e.g. PUP vs LVUP) or requires span revision; confirm applicable IRC:SP:84-2019 clause.",
                    )
                )
        return RuleExecutionResult(status="executed", findings=findings)
