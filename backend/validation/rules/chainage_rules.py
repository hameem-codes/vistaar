"""Chainage continuity and boundary validation rules (CH001, CH002, CH003)."""

from backend.normalization.models import ChainageSystem, StructureEntity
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


class Ch001ChainageGapsRule(ValidationRule):
    """CH001: Detect chainage gaps between consecutive main-carriageway TCS segments."""

    metadata = RuleMetadata(
        rule_id="CH001",
        rule_name="Chainage Gaps",
        description="Checks consecutive unique TCS segments within the same chainage system and road context for uncovered gaps.",
        severity=Severity.HIGH,
        required_inputs=["tcs_segments"],
        applicable_scope="design_chainage / main_carriageway",
        evidence_requirements=["start_chainage", "end_chainage", "source_refs"],
        rule_version="1.0.0",
    )

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        if not context.tcs_segments:
            return RuleExecutionResult(status="skipped", skip_reason="No normalized TCS segments available.")

        valid = [
            s for s in context.tcs_segments
            if s.start_chainage.normalized_metres is not None
            and s.end_chainage.normalized_metres is not None
        ]
        if not valid:
            return RuleExecutionResult(status="skipped", skip_reason="No TCS segments with parseable chainages.")

        ordered = sorted(valid, key=lambda s: (s.start_chainage.normalized_metres, s.end_chainage.normalized_metres))
        findings: list[ValidationFinding] = []
        for prev, curr in zip(ordered, ordered[1:]):
            if prev.road_context != curr.road_context:
                continue
            prev_end = prev.end_chainage.normalized_metres
            curr_start = curr.start_chainage.normalized_metres
            if curr_start > prev_end:
                gap_m = curr_start - prev_end
                findings.append(
                    self.make_finding(
                        finding_id=f"CH001_{prev.segment_id}_{curr.segment_id}",
                        verification_status=VerificationStatus.CONFIRMED,
                        source_documents=prev.source_refs + curr.source_refs,
                        extracted_value={"prev_end_m": prev_end, "next_start_m": curr_start, "gap_m": gap_m},
                        comparison_value=0,
                        explanation=f"Chainage gap of {gap_m} m between {prev.end_chainage.raw_value} and {curr.start_chainage.raw_value}.",
                        suggested_officer_action="Verify whether an unscheduled segment or structure transition accounts for this gap.",
                    )
                )
        return RuleExecutionResult(status="executed", findings=findings)


class Ch002ChainageOverlapsRule(ValidationRule):
    """CH002: Detect chainage overlaps between distinct consecutive TCS segments."""

    metadata = RuleMetadata(
        rule_id="CH002",
        rule_name="Chainage Overlaps",
        description="Checks consecutive unique TCS segments within the same road context for overlapping chainage intervals.",
        severity=Severity.HIGH,
        required_inputs=["tcs_segments"],
        applicable_scope="design_chainage / main_carriageway",
        evidence_requirements=["start_chainage", "end_chainage", "source_refs"],
        rule_version="1.0.0",
    )

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        if not context.tcs_segments:
            return RuleExecutionResult(status="skipped", skip_reason="No normalized TCS segments available.")

        valid = [
            s for s in context.tcs_segments
            if s.start_chainage.normalized_metres is not None
            and s.end_chainage.normalized_metres is not None
        ]
        if not valid:
            return RuleExecutionResult(status="skipped", skip_reason="No TCS segments with parseable chainages.")

        ordered = sorted(valid, key=lambda s: (s.start_chainage.normalized_metres, s.end_chainage.normalized_metres))
        findings: list[ValidationFinding] = []
        for prev, curr in zip(ordered, ordered[1:]):
            if prev.road_context != curr.road_context:
                continue
            prev_end = prev.end_chainage.normalized_metres
            curr_start = curr.start_chainage.normalized_metres
            if curr_start < prev_end:
                overlap_m = prev_end - curr_start
                findings.append(
                    self.make_finding(
                        finding_id=f"CH002_{prev.segment_id}_{curr.segment_id}",
                        verification_status=VerificationStatus.CONFIRMED,
                        source_documents=prev.source_refs + curr.source_refs,
                        extracted_value={"prev_end_m": prev_end, "next_start_m": curr_start, "overlap_m": overlap_m},
                        comparison_value=0,
                        explanation=f"Chainage overlap of {overlap_m} m between {prev.end_chainage.raw_value} and {curr.start_chainage.raw_value}.",
                        suggested_officer_action="Confirm whether overlapping TCS limits reflect dual carriageway/flyover transition or a schedule typo.",
                    )
                )
        return RuleExecutionResult(status="executed", findings=findings)


class Ch003StructuresOutsideLimitsRule(ValidationRule):
    """CH003: Detect structures whose chainages fall outside their chainage system's project limits."""

    metadata = RuleMetadata(
        rule_id="CH003",
        rule_name="Structures Outside Project Limits",
        description="Checks normalized structures against the project limits of their own chainage system (DESIGN vs DESIGN, EXISTING vs EXISTING).",
        severity=Severity.HIGH,
        required_inputs=["normalization_summary", "pp_structures", "schedule_a_structures", "schedule_b_structures"],
        applicable_scope="design_chainage & existing_chainage (never cross-mixed)",
        evidence_requirements=["structure_chainage", "project_alignment_limits", "source_refs"],
        rule_version="1.0.0",
    )

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        align = context.normalization_summary.project_alignment if context.normalization_summary else None
        if align is None:
            return RuleExecutionResult(status="skipped", skip_reason="Project alignment limits unavailable.")

        all_structs: list[StructureEntity] = (
            context.pp_structures + context.schedule_a_structures + context.schedule_b_structures
        )
        if not all_structs:
            return RuleExecutionResult(status="skipped", skip_reason="No normalized structures available.")

        findings: list[ValidationFinding] = []
        for st in all_structs:
            sys = st.chainage.chainage_system
            if sys == ChainageSystem.DESIGN:
                low, high = align.design_start_chainage_m, align.design_end_chainage_m
            elif sys == ChainageSystem.EXISTING:
                low, high = align.existing_start_chainage_m, align.existing_end_chainage_m
            else:
                continue

            if low is None or high is None:
                continue

            ch_m = st.chainage.normalized_metres
            if ch_m is None or st.chainage.is_ambiguous:
                findings.append(
                    self.make_finding(
                        finding_id=f"CH003_unverified_{st.structure_id}",
                        verification_status=VerificationStatus.UNVERIFIED,
                        source_documents=st.source_refs,
                        extracted_value=st.chainage.raw_value,
                        comparison_value={"min_m": low, "max_m": high, "system": sys.value},
                        explanation=f"Structure {st.structure_id} ({st.normalized_type}) has unparseable or ambiguous chainage '{st.chainage.raw_value}'.",
                        suggested_officer_action="Manually verify structure chainage and roadway context in source document.",
                    )
                )
                continue

            if ch_m < low or ch_m > high:
                findings.append(
                    self.make_finding(
                        finding_id=f"CH003_{st.structure_id}",
                        verification_status=VerificationStatus.CONFIRMED,
                        source_documents=st.source_refs,
                        extracted_value={"chainage_m": ch_m, "raw": st.chainage.raw_value, "system": sys.value},
                        comparison_value={"min_m": low, "max_m": high, "system": sys.value},
                        explanation=(
                            f"Structure {st.normalized_type} at {st.chainage.raw_value} ({ch_m} m) is outside "
                            f"{sys.value} project limits [{low} m, {high} m]."
                        ),
                        suggested_officer_action="Verify whether structure belongs to an adjoining package/cross-road or is a chainage typo.",
                    )
                )
        return RuleExecutionResult(status="executed", findings=findings)
