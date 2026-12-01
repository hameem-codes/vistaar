"""Pydantic models for the Vistaar Officer Workbench, audit trail, and corrections."""

from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field

from backend.normalization.models import DocumentReference
from backend.provenance.models import SourceLocator
from backend.validation.models import (
    OfficerDecision,
    Severity,
    ValidationFinding,
    VerificationStatus,
)


class ReviewAction(str, Enum):
    """Actions an officer can perform on a validation finding."""

    ACCEPT = "accept"
    REJECT = "reject"
    MARK_FOR_INVESTIGATION = "mark_for_investigation"
    ADD_REMARK = "add_remark"


class ReviewRequest(BaseModel):
    """Payload for submitting an officer review decision or remark."""

    action: ReviewAction
    reviewer: str = Field(min_length=1, description="Officer or demo reviewer identity.")
    reason: str | None = Field(
        default=None,
        description="Required when accepting or rejecting a finding; optional for remarks.",
    )


class FindingDetailResponse(BaseModel):
    """Finding enriched with latest review metadata and correction count."""

    finding: ValidationFinding
    latest_reviewer: str | None = None
    latest_reason: str | None = None
    updated_at_utc: datetime | None = None
    correction_count: int = 0


class FindingsListResponse(BaseModel):
    """Filtered list of findings plus summary counts."""

    total_matching: int
    counts_by_severity: dict[str, int] = Field(default_factory=dict)
    counts_by_verification_status: dict[str, int] = Field(default_factory=dict)
    counts_by_officer_decision: dict[str, int] = Field(default_factory=dict)
    items: list[FindingDetailResponse] = Field(default_factory=list)


class EvidenceItem(BaseModel):
    """Provenance record enriched with real supporting context from extracted JSONL."""

    file_name: str
    relative_path: str
    reference: str
    source_locator: SourceLocator
    supporting_context: str | dict | list | None = None


class EvidenceResponse(BaseModel):
    """Complete evidence payload for a single finding."""

    finding_id: str
    rule_id: str
    rule_version: str
    verification_status: VerificationStatus
    extracted_value: Any
    comparison_value: Any = None
    rule_explanation: str
    evidence_items: list[EvidenceItem] = Field(default_factory=list)


class AuditEntry(BaseModel):
    """Append-only audit trail entry for officer review and correction actions."""

    audit_id: str
    finding_id: str
    previous_state: OfficerDecision
    new_state: OfficerDecision
    action: str
    reviewer: str
    reason_or_remarks: str | None = None
    timestamp_utc: datetime


class ManualCorrectionRequest(BaseModel):
    """Authorized reviewer submission of a corrected engineering value."""

    field_name: str = Field(min_length=1)
    corrected_value: Any
    reason: str = Field(min_length=1)
    source_reference: str = Field(min_length=1)
    reviewer: str = Field(min_length=1)
    revalidate: bool = True


class ManualCorrectionRecord(BaseModel):
    """Persisted manual correction preserving original and corrected values."""

    correction_id: str
    finding_id: str
    field_name: str
    original_value: Any
    corrected_value: Any
    reason: str
    source_reference: str
    reviewer: str
    timestamp_utc: datetime


class CorrectionAndRevalidationResponse(BaseModel):
    """Result of recording a manual correction and optionally rerunning the affected rule."""

    correction: ManualCorrectionRecord
    revalidated_rule_id: str | None = None
    revalidation_findings_count: int | None = None
    updated_finding: FindingDetailResponse | None = None


class DashboardSummary(BaseModel):
    """Executive summary metrics for the Officer Workbench."""

    total_findings: int
    findings_by_severity: dict[str, int] = Field(default_factory=dict)
    confirmed_findings: int
    unverified_findings: int
    pending_review: int
    accepted_findings: int
    rejected_findings: int
    investigating_findings: int
    skipped_validation_checks: int
    skipped_rule_ids: list[str] = Field(default_factory=list)
    total_manual_corrections: int
    total_audit_entries: int
