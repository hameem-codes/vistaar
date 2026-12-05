"""Base classes and shared context for Vistaar validation rules."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from backend.matching.models import MatchingReport
from backend.normalization.models import (
    BoqItem,
    NormalizationSummary,
    StructureEntity,
    TcsSegment,
)
from backend.validation.models import (
    RuleMetadata,
    Severity,
    ValidationFinding,
    VerificationStatus,
)


@dataclass
class ValidationContext:
    """Read-only normalized inputs and manifests passed to validation rules."""

    normalization_summary: NormalizationSummary | None = None
    tcs_segments: list[TcsSegment] = field(default_factory=list)
    pp_structures: list[StructureEntity] = field(default_factory=list)
    schedule_a_structures: list[StructureEntity] = field(default_factory=list)
    schedule_b_structures: list[StructureEntity] = field(default_factory=list)
    boq_items: list[BoqItem] = field(default_factory=list)
    matching_report: MatchingReport | None = None
    formula_error_groups: list[dict[str, Any]] = field(default_factory=list)
    document_manifest: dict[str, Any] = field(default_factory=dict)
    extra_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class RuleExecutionResult:
    """Result returned by a single ValidationRule.evaluate() call."""

    status: str  # "executed" | "skipped"
    findings: list[ValidationFinding] = field(default_factory=list)
    skip_reason: str | None = None


class ValidationRule(ABC):
    """Abstract base class for all modular validation rules."""

    metadata: RuleMetadata

    @staticmethod
    def build_metadata(cfg: Any) -> RuleMetadata:
        """Build RuleMetadata from a validated RuleConfig."""
        return RuleMetadata(
            rule_id=cfg.rule_id,
            rule_name=cfg.rule_name,
            description=cfg.description,
            severity=cfg.default_severity,
            required_inputs=list(cfg.required_inputs),
            applicable_scope=cfg.applicable_scope,
            evidence_requirements=list(cfg.evidence_requirements),
            rule_version=cfg.version,
            standard_reference=cfg.clause.code if cfg.clause else None,
            clause_number=cfg.clause.clause_number if cfg.clause else None,
            standards_verification_status=cfg.clause.verification_status if cfg.clause else "Not recorded",
        )

    def init_from_config(self, rule_id: str, config: Any = None) -> Any:
        """Initialize self.config and self.metadata from a validated RuleConfig."""
        from backend.validation.config_loader import load_rule_config

        cfg = config if config is not None else load_rule_config(rule_id)
        self.config = cfg
        self.metadata = self.build_metadata(cfg)
        return cfg

    def make_finding(
        self,
        *,
        finding_id: str,
        verification_status: VerificationStatus,
        source_documents: list,
        extracted_value: Any,
        comparison_value: Any = None,
        explanation: str,
        suggested_officer_action: str,
        severity: Any = None,
        severity_rationale: str | None = None,
    ) -> ValidationFinding:
        """Build a ValidationFinding enforcing the evidence-required safeguard."""
        status = verification_status
        if status == VerificationStatus.CONFIRMED and not source_documents:
            # Safeguard: a finding without sufficient evidence must not be marked confirmed.
            status = VerificationStatus.UNVERIFIED

        sev = severity or self.metadata.severity
        rationale = severity_rationale or f"{sev.value} per {self.metadata.rule_id} ({self.metadata.rule_name}) v{self.metadata.rule_version}: {explanation}"
        return ValidationFinding(
            finding_id=finding_id,
            rule_id=self.metadata.rule_id,
            rule_version=self.metadata.rule_version,
            severity=sev,
            severity_rationale=rationale,
            verification_status=status,
            source_documents=source_documents,
            extracted_value=extracted_value,
            comparison_value=comparison_value,
            explanation=explanation,
            suggested_officer_action=suggested_officer_action,
        )

    @abstractmethod
    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        """Execute deterministic validation logic against `context`."""
        ...


_SEVERITY_PRECEDENCE = {
    Severity.CRITICAL: 4,
    Severity.MAJOR: 3,
    Severity.MINOR: 2,
    Severity.ADVISORY: 1,
}


def resolve_severity_with_precedence(
    default_severity: Severity,
    candidate_severities: list[Severity] | None = None,
) -> Severity:
    """Return the highest-precedence severity among default and candidate severities."""
    best = default_severity
    for cand in candidate_severities or []:
        if _SEVERITY_PRECEDENCE.get(cand, 0) > _SEVERITY_PRECEDENCE.get(best, 0):
            best = cand
    return best
