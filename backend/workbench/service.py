"""Business logic for evidence retrieval, officer review transitions, and manual corrections."""

import json
from pathlib import Path

from backend.extraction import load_manifest
from backend.validation import (
    OfficerDecision,
    load_validation_context,
    run_validation_engine,
)
from backend.workbench.models import (
    CorrectionAndRevalidationResponse,
    EvidenceItem,
    EvidenceResponse,
    FindingDetailResponse,
    ManualCorrectionRequest,
    ReviewAction,
    ReviewRequest,
)
from backend.workbench.store import WorkbenchStore


class InvalidTransitionError(ValueError):
    """Raised when an officer review action violates workflow state rules."""


class MissingReasonError(ValueError):
    """Raised when an action requires a non-empty reason or remark."""


def _lookup_supporting_context(processed_data_dir: Path, doc_id: str, reference: str, page: int | None, sheet: str | None, row: int | None) -> str | dict | list | None:
    """Fetch real supporting context from extracted JSONL without fabricating data."""
    manifest = load_manifest(processed_data_dir)
    meta = manifest.get(doc_id)
    if meta is None or not meta.output_jsonl_path:
        return None
    jsonl_path = Path(meta.output_jsonl_path)
    if not jsonl_path.exists():
        return None

    fallback_page_text: str | None = None
    sheet_row_cells: dict[str, object] = {}

    with jsonl_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            if rec.get("reference") == reference:
                content = rec.get("content")
                if isinstance(content, str) and len(content) > 800:
                    return content[:800] + "..."
                return content
            loc = rec.get("source_locator", {})
            if page is not None and loc.get("page") == page and rec.get("content_type") == "page_text":
                txt = rec.get("content")
                if isinstance(txt, str):
                    fallback_page_text = txt[:800] + ("..." if len(txt) > 800 else "")
            if sheet is not None and row is not None and loc.get("sheet") == sheet and loc.get("row") == row and rec.get("content_type") == "cell":
                cell_ref = loc.get("cell") or str(loc.get("col"))
                sheet_row_cells[cell_ref] = rec.get("content", {}).get("value")

    if sheet_row_cells:
        return {"sheet": sheet, "row": row, "cells": sheet_row_cells}
    return fallback_page_text


def get_finding_evidence(store: WorkbenchStore, finding_id: str) -> EvidenceResponse:
    """Retrieve complete provenance and real supporting context for a finding."""
    detail = store.get_finding(finding_id)
    if detail is None:
        raise KeyError(finding_id)
    f = detail.finding
    items: list[EvidenceItem] = []
    for ref in f.source_documents:
        ctx = _lookup_supporting_context(
            store.processed_data_dir,
            ref.document_id,
            ref.reference,
            ref.source_locator.page,
            ref.source_locator.sheet,
            ref.source_locator.row,
        )
        items.append(
            EvidenceItem(
                file_name=ref.file_name,
                relative_path=ref.relative_path,
                reference=ref.reference,
                source_locator=ref.source_locator,
                supporting_context=ctx,
            )
        )
    return EvidenceResponse(
        finding_id=f.finding_id,
        rule_id=f.rule_id,
        rule_version=f.rule_version,
        verification_status=f.verification_status,
        extracted_value=f.extracted_value,
        comparison_value=f.comparison_value,
        rule_explanation=f.explanation,
        evidence_items=items,
    )


def submit_review(
    store: WorkbenchStore,
    finding_id: str,
    request: ReviewRequest,
) -> FindingDetailResponse:
    """Validate state transition and persist officer review + append-only audit entry."""
    detail = store.get_finding(finding_id)
    if detail is None:
        raise KeyError(finding_id)

    curr = detail.finding.officer_decision
    reason = request.reason.strip() if request.reason else ""

    if request.action in (ReviewAction.ACCEPT, ReviewAction.REJECT) and not reason:
        raise MissingReasonError(f"Action '{request.action.value}' requires a non-empty reason.")
    if request.action == ReviewAction.ADD_REMARK and not reason:
        raise MissingReasonError("Action 'add_remark' requires non-empty remarks in 'reason'.")

    if request.action == ReviewAction.ACCEPT:
        if curr not in (OfficerDecision.PENDING, OfficerDecision.INVESTIGATING):
            raise InvalidTransitionError(
                f"Cannot accept finding from state '{curr.value}'; reopen for investigation first."
            )
        new_state = OfficerDecision.ACCEPTED
    elif request.action == ReviewAction.REJECT:
        if curr not in (OfficerDecision.PENDING, OfficerDecision.INVESTIGATING):
            raise InvalidTransitionError(
                f"Cannot reject finding from state '{curr.value}'; reopen for investigation first."
            )
        new_state = OfficerDecision.REJECTED
    elif request.action == ReviewAction.MARK_FOR_INVESTIGATION:
        new_state = OfficerDecision.INVESTIGATING
    elif request.action == ReviewAction.ADD_REMARK:
        new_state = curr
    else:
        raise InvalidTransitionError(f"Unsupported review action: {request.action}")

    return store.update_finding_decision(
        finding_id=finding_id,
        previous_state=curr,
        new_state=new_state,
        action=request.action.value,
        reviewer=request.reviewer.strip(),
        reason_or_remarks=reason or None,
    )


def submit_manual_correction(
    store: WorkbenchStore,
    finding_id: str,
    request: ManualCorrectionRequest,
) -> CorrectionAndRevalidationResponse:
    """Record a manual correction and optionally rerun only the affected rule in memory."""
    detail = store.get_finding(finding_id)
    if detail is None:
        raise KeyError(finding_id)

    finding = detail.finding
    correction = store.record_manual_correction(
        finding_id=finding_id,
        field_name=request.field_name,
        original_value=finding.extracted_value,
        corrected_value=request.corrected_value,
        reason=request.reason,
        source_reference=request.source_reference,
        reviewer=request.reviewer,
    )

    if not request.revalidate:
        return CorrectionAndRevalidationResponse(
            correction=correction,
            updated_finding=store.get_finding(finding_id),
        )

    # Apply correction strictly in memory without mutating normalized JSON files
    ctx = load_validation_context(store.processed_data_dir)
    if finding.rule_id == "BQ001" and finding_id.startswith("BQ001_"):
        target_boq_id = finding_id.removeprefix("BQ001_")
        for item in ctx.boq_items:
            if item.boq_id == target_boq_id and request.field_name in ("amount", "quantity", "rate"):
                setattr(item, request.field_name, float(request.corrected_value))
    elif finding.rule_id == "CH003":
        target_st_id = finding_id.removeprefix("CH003_unverified_").removeprefix("CH003_")
        for st in ctx.pp_structures + ctx.schedule_a_structures + ctx.schedule_b_structures:
            if st.structure_id == target_st_id and request.field_name == "chainage_m":
                st.chainage.normalized_metres = int(request.corrected_value)
                st.chainage.is_ambiguous = False

    reval_report = run_validation_engine(
        store.processed_data_dir,
        context=ctx,
        enabled_rule_ids=[finding.rule_id],
        persist=False,
    )
    store.sync_validation_report(reval_report)

    return CorrectionAndRevalidationResponse(
        correction=correction,
        revalidated_rule_id=finding.rule_id,
        revalidation_findings_count=reval_report.total_findings,
        updated_finding=store.get_finding(finding_id),
    )
