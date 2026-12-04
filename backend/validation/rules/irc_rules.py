"""IRC standards compliance rule (IRC001)."""

from backend.validation.base import (
    RuleExecutionResult,
    ValidationContext,
    ValidationRule,
)
from backend.validation.config_loader import RuleConfig, load_rule_config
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

    metadata = ValidationRule.build_metadata(load_rule_config("IRC001"))

    def __init__(self, config: RuleConfig | None = None) -> None:
        cfg = self.init_from_config("IRC001", config)
        if "min_horizontal_clearance_m" not in cfg.parameters or not cfg.parameters["min_horizontal_clearance_m"]:
            raise ValueError("IRC001 RuleConfig must define non-empty parameters.min_horizontal_clearance_m.")
        raw_thresholds = cfg.parameters["min_horizontal_clearance_m"]
        self.thresholds = {str(k): float(v) for k, v in raw_thresholds.items()}

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        if not self.config.enabled:
            return RuleExecutionResult(status="skipped", skip_reason="Rule disabled in configuration.")
        candidates = [
            st for st in (context.pp_structures + context.schedule_b_structures)
            if st.normalized_type in self.thresholds
            and st.span_length_m is not None
        ]
        if not candidates:
            return RuleExecutionResult(
                status="skipped",
                skip_reason="No proposed VUP/LVUP/SVUP structures with explicit span_length_m available.",
            )

        findings: list[ValidationFinding] = []
        for st in candidates:
            min_req = self.thresholds[st.normalized_type]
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
