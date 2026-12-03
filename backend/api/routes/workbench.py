"""Officer Workbench API routes for findings, evidence, reviews, audit, corrections, and dashboard."""

from collections import Counter
from fastapi import APIRouter, Depends, HTTPException, Query

from backend.api.routes.projects import resolve_project_processed_dir
from backend.config import Settings, get_settings
from backend.validation import OfficerDecision, Severity, VerificationStatus
from backend.workbench import (
    AuditEntry,
    CorrectionAndRevalidationResponse,
    DashboardSummary,
    EvidenceResponse,
    FindingDetailResponse,
    FindingsListResponse,
    InvalidTransitionError,
    ManualCorrectionRecord,
    ManualCorrectionRequest,
    MissingReasonError,
    ReviewRequest,
    WorkbenchStore,
    get_finding_evidence,
    submit_manual_correction,
    submit_review,
)

router = APIRouter(prefix="/api/v1/workbench", tags=["workbench"])


def _get_store(
    project_id: str | None = Query(default=None),
    settings: Settings = Depends(get_settings),
) -> WorkbenchStore:
    return WorkbenchStore(resolve_project_processed_dir(settings, project_id))


@router.get("/findings", response_model=FindingsListResponse, summary="List and filter validation findings")
def list_findings(
    rule_id: str | None = Query(default=None),
    severity: Severity | None = Query(default=None),
    verification_status: VerificationStatus | None = Query(default=None),
    officer_decision: OfficerDecision | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    store: WorkbenchStore = Depends(_get_store),
) -> FindingsListResponse:
    items = store.list_findings(
        rule_id=rule_id,
        severity=severity,
        verification_status=verification_status,
        officer_decision=officer_decision,
    )
    sev_counts = dict(sorted(Counter(i.finding.severity.value for i in items).items()))
    ver_counts = dict(sorted(Counter(i.finding.verification_status.value for i in items).items()))
    dec_counts = dict(sorted(Counter(i.finding.officer_decision.value for i in items).items()))
    paged = items[offset : offset + limit]
    return FindingsListResponse(
        total_matching=len(items),
        counts_by_severity=sev_counts,
        counts_by_verification_status=ver_counts,
        counts_by_officer_decision=dec_counts,
        items=paged,
    )


@router.get("/findings/{finding_id}", response_model=FindingDetailResponse, summary="Retrieve an individual finding")
def get_finding(
    finding_id: str,
    store: WorkbenchStore = Depends(_get_store),
) -> FindingDetailResponse:
    detail = store.get_finding(finding_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Finding '{finding_id}' not found.")
    return detail


@router.get("/findings/{finding_id}/evidence", response_model=EvidenceResponse, summary="Retrieve finding provenance and supporting context")
def get_evidence(
    finding_id: str,
    store: WorkbenchStore = Depends(_get_store),
) -> EvidenceResponse:
    try:
        return get_finding_evidence(store, finding_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Finding '{finding_id}' not found.")


@router.post("/findings/{finding_id}/review", response_model=FindingDetailResponse, summary="Submit officer review decision or remark")
def review_finding(
    finding_id: str,
    request: ReviewRequest,
    store: WorkbenchStore = Depends(_get_store),
) -> FindingDetailResponse:
    try:
        return submit_review(store, finding_id, request)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Finding '{finding_id}' not found.")
    except (MissingReasonError, InvalidTransitionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/findings/{finding_id}/audit", response_model=list[AuditEntry], summary="Retrieve append-only audit history for a finding")
def get_finding_audit(
    finding_id: str,
    store: WorkbenchStore = Depends(_get_store),
) -> list[AuditEntry]:
    if store.get_finding(finding_id) is None:
        raise HTTPException(status_code=404, detail=f"Finding '{finding_id}' not found.")
    return store.get_audit_trail(finding_id)


@router.post("/findings/{finding_id}/correct", response_model=CorrectionAndRevalidationResponse, summary="Submit manual correction and optionally revalidate affected rule")
def correct_finding(
    finding_id: str,
    request: ManualCorrectionRequest,
    store: WorkbenchStore = Depends(_get_store),
) -> CorrectionAndRevalidationResponse:
    try:
        return submit_manual_correction(store, finding_id, request)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Finding '{finding_id}' not found.")


@router.get("/findings/{finding_id}/corrections", response_model=list[ManualCorrectionRecord], summary="Retrieve manual correction history for a finding")
def get_finding_corrections(
    finding_id: str,
    store: WorkbenchStore = Depends(_get_store),
) -> list[ManualCorrectionRecord]:
    if store.get_finding(finding_id) is None:
        raise HTTPException(status_code=404, detail=f"Finding '{finding_id}' not found.")
    return store.get_corrections(finding_id)


@router.get("/dashboard", response_model=DashboardSummary, summary="Retrieve Officer Workbench dashboard summary")
def get_dashboard(
    store: WorkbenchStore = Depends(_get_store),
) -> DashboardSummary:
    return store.get_dashboard_summary()
