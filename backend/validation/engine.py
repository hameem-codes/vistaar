"""Deterministic validation execution service."""

from datetime import datetime, timezone
import json
from pathlib import Path
from uuid import uuid4

from backend.config import get_settings
from backend.extraction import load_manifest
from backend.matching.models import MatchingReport
from backend.normalization.models import (
    BoqItem,
    NormalizationSummary,
    StructureEntity,
    TcsSegment,
)
from backend.validation.base import ValidationContext
from backend.validation.config_loader import compute_config_sha256, load_all_rule_configs
from backend.validation.models import (
    RuleExecutionSummary,
    ValidationFinding,
    ValidationRunReport,
    VerificationStatus,
    apply_confidence_gate,
)
from backend.validation.registry import RuleRegistry
from backend.validation.rules.boq_rules import (
    Bq001QuantityRateArithmeticRule,
    Bq002DuplicateBoqItemsRule,
    Bq003BoqVsScheduleQuantityRule,
)
from backend.validation.rules.chainage_rules import (
    Ch001ChainageGapsRule,
    Ch002ChainageOverlapsRule,
    Ch003StructuresOutsideLimitsRule,
)
from backend.validation.rules.completeness_rules import (
    Cp001MissingScheduleDrawingRefsRule,
)
from backend.validation.rules.cross_doc_rules import (
    Xd001StructureDimensionMismatchRule,
    Xd002ProjectLengthInconsistencyRule,
)
from backend.validation.rules.formula_error_rules import Fe001FormulaErrorRule


def _load_formula_error_groups(processed_data_dir: Path) -> list[dict]:
    p = processed_data_dir / "audits" / "formula_error_groups.json"
    if not p.exists():
        return []
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return [g for g in raw if isinstance(g, dict)]
        if isinstance(raw, dict) and isinstance(raw.get("groups"), list):
            return [g for g in raw["groups"] if isinstance(g, dict)]
    except Exception:
        return []
    return []
from backend.validation.rules.irc_rules import Irc001UnderpassHorizontalClearanceRule


def build_default_registry() -> RuleRegistry:
    """Create the default ordered Vistaar validation rule registry."""
    configs = load_all_rule_configs()
    registry = RuleRegistry()
    for rule in (
        Ch001ChainageGapsRule(config=configs["CH001"]),
        Ch002ChainageOverlapsRule(config=configs["CH002"]),
        Ch003StructuresOutsideLimitsRule(config=configs["CH003"]),
        Xd001StructureDimensionMismatchRule(config=configs["XD001"]),
        Xd002ProjectLengthInconsistencyRule(config=configs["XD002"]),
        Bq001QuantityRateArithmeticRule(config=configs["BQ001"]),
        Bq002DuplicateBoqItemsRule(config=configs["BQ002"]),
        Bq003BoqVsScheduleQuantityRule(config=configs["BQ003"]),
        Cp001MissingScheduleDrawingRefsRule(config=configs["CP001"]),
        Irc001UnderpassHorizontalClearanceRule(config=configs["IRC001"]),
        Fe001FormulaErrorRule(config=configs["FE001"]),
    ):
        registry.register(rule)
    return registry


def load_validation_context(processed_data_dir: Path) -> ValidationContext:
    """Load normalized Phase 3 artifacts from `processed_data_dir`."""
    resolved = processed_data_dir.resolve()
    norm_dir = resolved / "normalized"

    summary_path = norm_dir / "summary.json"
    summary = (
        NormalizationSummary.model_validate_json(summary_path.read_text(encoding="utf-8"))
        if summary_path.exists()
        else None
    )

    def _load_list(filename: str, model_cls):
        p = norm_dir / filename
        if not p.exists():
            return []
        return [model_cls.model_validate(item) for item in json.loads(p.read_text(encoding="utf-8"))]

    match_path = norm_dir / "matching_report.json"
    matching_report = (
        MatchingReport.model_validate_json(match_path.read_text(encoding="utf-8"))
        if match_path.exists()
        else None
    )

    return ValidationContext(
        normalization_summary=summary,
        tcs_segments=_load_list("tcs_segments.json", TcsSegment),
        pp_structures=_load_list("structures_plan_profile.json", StructureEntity),
        schedule_a_structures=_load_list("structures_schedule_a.json", StructureEntity),
        schedule_b_structures=_load_list("structures_schedule_b.json", StructureEntity),
        boq_items=_load_list("boq_items.json", BoqItem),
        matching_report=matching_report,
        formula_error_groups=_load_formula_error_groups(resolved),
        document_manifest=load_manifest(resolved),
    )


def run_validation_engine(
    processed_data_dir: Path,
    *,
    context: ValidationContext | None = None,
    registry: RuleRegistry | None = None,
    enabled_rule_ids: list[str] | None = None,
    persist: bool = True,
    verification_confidence_threshold: float | None = None,
) -> ValidationRunReport:
    """Execute deterministic validation rules and persist validation_report.json."""
    resolved = processed_data_dir.resolve()
    ctx = context or load_validation_context(resolved)
    reg = registry or build_default_registry()
    rules = reg.list_rules(enabled_ids=enabled_rule_ids)
    threshold = (
        verification_confidence_threshold
        if verification_confidence_threshold is not None
        else get_settings().verification_confidence_threshold
    )

    run_id = f"val_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid4().hex[:8]}"
    rule_summaries: list[RuleExecutionSummary] = []
    all_findings: list[ValidationFinding] = []
    executed_count = 0
    skipped_count = 0

    for rule in rules:
        rule_threshold = (
            rule.config.min_input_confidence
            if (hasattr(rule, "config") and rule.config.min_input_confidence is not None)
            else threshold
        )
        res = rule.evaluate(ctx)
        for f in res.findings:
            if f.verification_status == VerificationStatus.CONFIRMED:
                if f.confidence is None and f.source_documents:
                    confs = [d.confidence for d in f.source_documents]
                    if all(c is not None for c in confs):
                        f.confidence = min(float(c) for c in confs if c is not None)
                apply_confidence_gate(
                    f,
                    contributing_confidences=[f.confidence],
                    threshold=rule_threshold,
                )
        if res.status == "skipped":
            skipped_count += 1
        else:
            executed_count += 1

        confirmed_c = sum(1 for f in res.findings if f.verification_status == VerificationStatus.CONFIRMED)
        unverified_c = sum(1 for f in res.findings if f.verification_status == VerificationStatus.UNVERIFIED)
        with_ev_c = sum(1 for f in res.findings if len(f.source_documents) > 0)

        rule_summaries.append(
            RuleExecutionSummary(
                rule_id=rule.metadata.rule_id,
                rule_name=rule.metadata.rule_name,
                rule_version=rule.metadata.rule_version,
                config_source=f"yaml:{rule.config.version}" if hasattr(rule, "config") else "python_metadata",
                config_sha256=compute_config_sha256(rule.config) if hasattr(rule, "config") else None,
                severity=rule.metadata.severity,
                applicable_scope=rule.metadata.applicable_scope,
                status=res.status,
                skip_reason=res.skip_reason,
                findings_count=len(res.findings),
                confirmed_count=confirmed_c,
                unverified_count=unverified_c,
                findings_with_evidence_count=with_ev_c,
                standard_reference=rule.metadata.standard_reference,
                clause_number=rule.metadata.clause_number,
                standards_verification_status=rule.metadata.standards_verification_status,
            )
        )
        all_findings.extend(res.findings)

    total_f = len(all_findings)
    confirmed_f = sum(1 for f in all_findings if f.verification_status == VerificationStatus.CONFIRMED)
    unverified_f = sum(1 for f in all_findings if f.verification_status == VerificationStatus.UNVERIFIED)
    ambiguous_links = (
        sum(1 for m in ctx.matching_report.matches if m.classification.value == "ambiguous_match")
        if ctx.matching_report is not None
        else 0
    )
    low_conf_downgraded = sum(1 for f in all_findings if f.confidence_gate_reason is not None)
    with_ev_total = sum(1 for f in all_findings if len(f.source_documents) > 0)
    ev_pct = round(100.0 * with_ev_total / total_f, 2) if total_f else 100.0

    report = ValidationRunReport(
        run_id=run_id,
        executed_at_utc=datetime.now(timezone.utc),
        processed_data_dir=str(resolved),
        total_rules=len(rules),
        executed_rules=executed_count,
        skipped_rules=skipped_count,
        total_findings=total_f,
        confirmed_findings=confirmed_f,
        unverified_findings=unverified_f,
        skipped_ambiguous_links=ambiguous_links,
        skipped_low_confidence_findings=low_conf_downgraded,
        evidence_coverage_pct=ev_pct,
        rule_summaries=rule_summaries,
        findings=all_findings,
    )

    if persist:
        val_dir = resolved / "validation"
        val_dir.mkdir(parents=True, exist_ok=True)
        (val_dir / "validation_report.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")

    return report
