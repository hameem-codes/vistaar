"""Pydantic models for deterministic engineering validation findings and reports."""

from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field

from backend.normalization.models import DocumentReference


class Severity(str, Enum):
    """Canonical PRD v3 severity classification with backward-compatible legacy aliases."""

    CRITICAL = "Critical"
    MAJOR = "Major"
    MINOR = "Minor"
    ADVISORY = "Advisory"

    # Python enum aliases for backward compatibility with existing references
    HIGH = MAJOR
    MEDIUM = MINOR
    LOW = ADVISORY
    INFO = ADVISORY

    @classmethod
    def _missing_(cls, value: object) -> "Severity | None":
        if isinstance(value, str):
            norm = value.strip().lower()
            legacy_map = {
                "critical": cls.CRITICAL,
                "major": cls.MAJOR,
                "high": cls.MAJOR,
                "minor": cls.MINOR,
                "medium": cls.MINOR,
                "advisory": cls.ADVISORY,
                "low": cls.ADVISORY,
                "info": cls.ADVISORY,
            }
            return legacy_map.get(norm)
        return None


class VerificationStatus(str, Enum):
    """Verification status of a finding (never auto-accepted as officer decision)."""

    CONFIRMED = "confirmed"
    UNVERIFIED = "unverified"
    SKIPPED = "skipped"


class OfficerDecision(str, Enum):
    """Human-in-the-loop review state ('Officer decides')."""

    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    INVESTIGATING = "investigating"
    DEFERRED = "deferred"


class RuleMetadata(BaseModel):
    """Declarative metadata describing a deterministic validation rule."""

    rule_id: str
    rule_name: str
    description: str
    severity: Severity
    required_inputs: list[str]
    applicable_scope: str
    evidence_requirements: list[str]
    rule_version: str = "1.0.0"
    standard_reference: str | None = None
    clause_number: str | None = None
    standards_verification_status: str = "Not recorded"


class ValidationFinding(BaseModel):
    """Individual deterministic validation finding with full provenance."""

    finding_id: str
    rule_id: str
    rule_version: str
    config_source: str = "python_metadata"
    config_sha256: str | None = None
    severity: Severity
    verification_status: VerificationStatus
    officer_decision: OfficerDecision = OfficerDecision.PENDING
    confidence: float | None = None
    confidence_gate_reason: str | None = None
    review_label: str = "Machine-generated, pending officer review"
    severity_rationale: str | None = None
    source_documents: list[DocumentReference] = Field(default_factory=list)
    extracted_value: Any
    comparison_value: Any = None
    explanation: str
    suggested_officer_action: str


class RuleExecutionSummary(BaseModel):
    """Per-rule execution status and finding counts."""

    rule_id: str
    rule_name: str
    rule_version: str
    config_source: str = "python_metadata"
    config_sha256: str | None = None
    severity: Severity
    applicable_scope: str
    status: str  # "executed" | "skipped"
    skip_reason: str | None = None
    findings_count: int = 0
    confirmed_count: int = 0
    unverified_count: int = 0
    findings_with_evidence_count: int = 0
    standard_reference: str | None = None
    clause_number: str | None = None
    standards_verification_status: str = "Not recorded"


class ValidationRunReport(BaseModel):
    """Aggregate report for a Phase 4 deterministic validation run."""

    run_id: str
    executed_at_utc: datetime
    processed_data_dir: str
    total_rules: int
    executed_rules: int
    skipped_rules: int
    total_findings: int
    confirmed_findings: int
    unverified_findings: int
    skipped_ambiguous_links: int = 0
    skipped_low_confidence_findings: int = 0
    evidence_coverage_pct: float
    rule_summaries: list[RuleExecutionSummary] = Field(default_factory=list)
    findings: list[ValidationFinding] = Field(default_factory=list)


def compute_finding_confidence(confidences: list[float | None]) -> float | None:
    """Return min(confidences), or None if empty or any contributing confidence is missing."""
    if not confidences or any(c is None for c in confidences):
        return None
    return min(float(c) for c in confidences if c is not None)


def apply_confidence_gate(
    finding: ValidationFinding,
    *,
    contributing_confidences: list[float | None],
    entity_match_confidence: float | None = None,
    require_entity_match: bool = False,
    threshold: float = 0.80,
    has_ambiguous_match: bool = False,
) -> ValidationFinding:
    """Inherit minimum confidence and downgrade CONFIRMED findings that fail threshold/ambiguity gates."""
    all_confs = list(contributing_confidences)
    if require_entity_match or entity_match_confidence is not None:
        all_confs.append(entity_match_confidence)
    fc = compute_finding_confidence(all_confs)
    finding.confidence = fc
    if finding.verification_status == VerificationStatus.CONFIRMED:
        if has_ambiguous_match:
            finding.verification_status = VerificationStatus.UNVERIFIED
            finding.confidence_gate_reason = "Ambiguous entity match cannot produce confirmed finding."
        elif fc is None:
            finding.verification_status = VerificationStatus.UNVERIFIED
            finding.confidence_gate_reason = "Missing contributing fact or entity-match confidence."
        elif fc < threshold:
            finding.verification_status = VerificationStatus.UNVERIFIED
            finding.confidence_gate_reason = f"Finding confidence {fc:.2f} below threshold {threshold:.2f}."
    return finding
