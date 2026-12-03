"""Pydantic models for deterministic engineering validation findings and reports."""

from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field

from backend.normalization.models import DocumentReference


class Severity(str, Enum):
    """Severity classification for validation findings."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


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
    severity: Severity
    verification_status: VerificationStatus
    officer_decision: OfficerDecision = OfficerDecision.PENDING
    confidence: float | None = None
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
    evidence_coverage_pct: float
    rule_summaries: list[RuleExecutionSummary] = Field(default_factory=list)
    findings: list[ValidationFinding] = Field(default_factory=list)
