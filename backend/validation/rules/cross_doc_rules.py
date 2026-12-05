"""Cross-document validation rules (XD001, XD002)."""

import re

from backend.matching.models import MatchClassification
from backend.validation.base import (
    RuleExecutionResult,
    ValidationContext,
    ValidationRule,
    resolve_severity_with_precedence,
)
from backend.validation.config_loader import RuleConfig
from backend.validation.models import (
    RuleMetadata,
    Severity,
    ValidationFinding,
    VerificationStatus,
)


_SPAN_GROUP_RE = re.compile(
    r"^\s*(\d+)\s*[xX×]\s*(\d+(?:\.\d+)?)\s*(?:m|mtrs?|metres?|meters?)?\s*$",
    re.IGNORECASE,
)


def parse_compound_span_total_m(raw: str | None) -> tuple[int, float] | None:
    """Parse compound span expressions like '4X35+8X30m' into (total_spans, total_length_m).

    Returns None if the expression is empty, malformed, or has non-positive values.
    """
    if not raw or not raw.strip():
        return None
    parts = raw.split("+")
    total_spans = 0
    total_length_m = 0.0
    for part in parts:
        m = _SPAN_GROUP_RE.match(part)
        if not m:
            return None
        count = int(m.group(1))
        length_m = float(m.group(2))
        if count <= 0 or length_m <= 0:
            return None
        total_spans += count
        total_length_m += count * length_m
    return total_spans, round(total_length_m, 4)


class Xd001StructureDimensionMismatchRule(ValidationRule):
    """XD001: Flag span/dimension mismatches on deterministically matched structures."""

    def __init__(self, config: RuleConfig | None = None) -> None:
        cfg = self.init_from_config("XD001", config)
        if cfg.tolerance is None:
            raise ValueError("XD001 RuleConfig must define a tolerance.")
        self.abs_tol_m = float(cfg.tolerance.value)
        self.rel_pct = float(cfg.tolerance.relative_pct or 0.0) / 100.0
        self.primary_types = {str(t).lower() for t in cfg.parameters.get("primary_design_structure_types", [])}
        self.escalated_severity = Severity(cfg.parameters.get("escalated_severity", "Critical"))

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        if not self.config.enabled:
            return RuleExecutionResult(status="skipped", skip_reason="Rule disabled in configuration.")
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

            is_primary = left.normalized_type.lower() in self.primary_types or right.normalized_type.lower() in self.primary_types
            sev = resolve_severity_with_precedence(
                self.metadata.severity,
                [self.escalated_severity] if is_primary else [],
            )
            xd_rationale = (
                f"Escalated to {sev.value} per XD001 rubric: primary design parameter ({left.normalized_type})."
                if is_primary
                else f"Assigned default {sev.value} per XD001 rubric: non-primary structure ({left.normalized_type})."
            )

            left_compound = parse_compound_span_total_m(left.dimensions_raw)
            right_compound = parse_compound_span_total_m(right.dimensions_raw)
            if left_compound is not None and right_compound is not None:
                diff_m = abs(left_compound[1] - right_compound[1])
                tol_m = max(self.abs_tol_m, self.rel_pct * max(left_compound[1], right_compound[1]))
                if diff_m > tol_m:
                    findings.append(
                        self.make_finding(
                            finding_id=f"XD001_{left.structure_id}_{right.structure_id}",
                            verification_status=VerificationStatus.CONFIRMED,
                            severity=sev,
                            severity_rationale=xd_rationale,
                            source_documents=left.source_refs + right.source_refs,
                            extracted_value=left.dimensions_raw,
                            comparison_value=right.dimensions_raw,
                            explanation=(
                                f"Span dimension mismatch for {left.normalized_type} at {left.chainage.raw_value}: "
                                f"Plan & Profile='{left.dimensions_raw}' ({left_compound[1]} m) vs "
                                f"Schedule B='{right.dimensions_raw}' ({right_compound[1]} m), "
                                f"diff={diff_m:.3f} m > tol={tol_m:.3f} m."
                            ),
                            suggested_officer_action=self.config.suggested_action,
                        )
                    )
                continue

            if (
                left.span_count is not None
                and right.span_count is not None
                and left.span_length_m is not None
                and right.span_length_m is not None
            ):
                diff_m = abs(left.span_length_m - right.span_length_m)
                tol_m = max(self.abs_tol_m, self.rel_pct * max(left.span_length_m, right.span_length_m))
                if left.span_count != right.span_count or diff_m > tol_m:
                    findings.append(
                        self.make_finding(
                            finding_id=f"XD001_{left.structure_id}_{right.structure_id}",
                            verification_status=VerificationStatus.CONFIRMED,
                            severity=sev,
                            source_documents=left.source_refs + right.source_refs,
                            extracted_value=left.dimensions_raw,
                            comparison_value=right.dimensions_raw,
                            explanation=(
                                f"Span dimension mismatch for {left.normalized_type} at {left.chainage.raw_value}: "
                                f"Plan & Profile='{left.dimensions_raw}' vs Schedule B='{right.dimensions_raw}'."
                            ),
                            suggested_officer_action=self.config.suggested_action,
                        )
                    )

        return RuleExecutionResult(status="executed", findings=findings)


class Xd002ProjectLengthInconsistencyRule(ValidationRule):
    """XD002: Compare design corridor length against sum of unique TCS segments."""

    def __init__(self, config: RuleConfig | None = None) -> None:
        cfg = self.init_from_config("XD002", config)
        if cfg.tolerance is None:
            raise ValueError("XD002 RuleConfig must define a tolerance.")
        self.abs_tol_m = float(cfg.tolerance.value)
        self.rel_pct = float(cfg.tolerance.relative_pct or 0.0) / 100.0

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        if not self.config.enabled:
            return RuleExecutionResult(status="skipped", skip_reason="Rule disabled in configuration.")
        align = context.normalization_summary.project_alignment if context.normalization_summary else None
        if align is None or align.design_length_m is None or align.design_length_m <= 0 or not context.tcs_segments:
            return RuleExecutionResult(status="skipped", skip_reason="Alignment design length or TCS segments unavailable.")

        tcs_sum = sum(s.length_m for s in context.tcs_segments)
        diff_m = abs(tcs_sum - align.design_length_m)
        tol_m = max(self.abs_tol_m, align.design_length_m * self.rel_pct)
        findings: list[ValidationFinding] = []
        if diff_m > tol_m:
            sample_refs = context.tcs_segments[0].source_refs[:2]
            findings.append(
                self.make_finding(
                    finding_id="XD002_design_vs_tcs_sum",
                    verification_status=VerificationStatus.CONFIRMED,
                    source_documents=sample_refs,
                    extracted_value=tcs_sum,
                    comparison_value=align.design_length_m,
                    explanation=(
                        f"Sum of unique TCS segments ({tcs_sum} m) differs from alignment design span "
                        f"({align.design_length_m} m) by {diff_m} m (tolerance {tol_m:.1f} m)."
                    ),
                    suggested_officer_action="Reconcile TCS Schedule total length against design start/end chainages.",
                )
            )
        return RuleExecutionResult(status="executed", findings=findings)
