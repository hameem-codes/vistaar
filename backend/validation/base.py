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
    ) -> ValidationFinding:
        """Build a ValidationFinding enforcing the evidence-required safeguard."""
        status = verification_status
        if status == VerificationStatus.CONFIRMED and not source_documents:
            # Safeguard: a finding without sufficient evidence must not be marked confirmed.
            status = VerificationStatus.UNVERIFIED

        return ValidationFinding(
            finding_id=finding_id,
            rule_id=self.metadata.rule_id,
            rule_version=self.metadata.rule_version,
            severity=severity or self.metadata.severity,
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
