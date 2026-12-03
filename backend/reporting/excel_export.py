"""Structured 7-sheet Excel workbook export using openpyxl."""

from datetime import datetime, timezone
import json
from pathlib import Path
import openpyxl
from openpyxl.styles import Font

from backend.reporting.models import ExportMetadata, ReportSnapshot
from backend.validation.models import VerificationStatus


def _stringify(val: object) -> str:
    if val is None:
        return ""
    if isinstance(val, (dict, list)):
        return json.dumps(val, ensure_ascii=False)
    return str(val)


def _format_sources(detail) -> tuple[str, str]:
    if not detail.finding.source_documents:
        return "", ""
    docs = "; ".join(dict.fromkeys(r.file_name for r in detail.finding.source_documents))
    refs = "; ".join(f"{r.file_name}:{r.reference}" for r in detail.finding.source_documents)
    return docs, refs


def _write_findings_sheet(ws, details: list) -> None:
    headers = [
        "Finding ID",
        "Rule ID",
        "Rule Version",
        "Severity",
        "Verification Status",
        "Source Documents",
        "Source References",
        "Extracted Value",
        "Comparison Value",
        "Explanation",
        "Suggested Officer Action",
        "Officer Decision",
        "Latest Reviewer",
        "Officer Remarks",
        "Correction Count",
    ]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    for d in details:
        f = d.finding
        docs, refs = _format_sources(d)
        ws.append([
            f.finding_id,
            f.rule_id,
            f.rule_version,
            f.severity.value,
            f.verification_status.value,
            docs,
            refs,
            _stringify(f.extracted_value),
            _stringify(f.comparison_value),
            f.explanation,
            f.suggested_officer_action,
            f.officer_decision.value,
            d.latest_reviewer or "",
            d.latest_reason or "",
            d.correction_count,
        ])


def generate_excel_export(snapshot: ReportSnapshot, output_dir: Path) -> ExportMetadata:
    """Create a 7-sheet Excel workbook and return ExportMetadata."""
    out_dir = output_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    run_id = snapshot.validation_run.run_id if snapshot.validation_run else "no_run"
    xlsx_path = out_dir / f"vistaar_validation_export_{run_id}.xlsx"
    now_utc = datetime.now(timezone.utc)

    wb = openpyxl.Workbook()

    # 1. Executive Summary
    ws_exec = wb.active
    ws_exec.title = "Executive Summary"
    summary_rows = [
        ["Vistaar — DPR Validation Export", ""],
        ["Project", snapshot.project_name],
        ["Validation Run ID", run_id],
        ["Validation Timestamp (UTC)", snapshot.validation_run.executed_at_utc.isoformat() if snapshot.validation_run else "N/A"],
        ["Export Generated (UTC)", now_utc.isoformat()],
        ["Cached Demo Mode", str(snapshot.demo_mode_active)],
        ["Total Findings", snapshot.dashboard.total_findings],
        ["Confirmed Findings", snapshot.dashboard.confirmed_findings],
        ["Unverified Findings", snapshot.dashboard.unverified_findings],
        ["Pending Review", snapshot.dashboard.pending_review],
        ["Accepted Findings", snapshot.dashboard.accepted_findings],
        ["Rejected Findings", snapshot.dashboard.rejected_findings],
        ["Investigating Findings", snapshot.dashboard.investigating_findings],
        ["Skipped Checks", snapshot.dashboard.skipped_validation_checks],
        ["Manual Corrections", snapshot.dashboard.total_manual_corrections],
        ["Audit Entries", snapshot.dashboard.total_audit_entries],
    ]
    for row in summary_rows:
        ws_exec.append(row)
    ws_exec["A1"].font = Font(bold=True, size=13)

    # 2. All Findings
    ws_all = wb.create_sheet("All Findings")
    _write_findings_sheet(ws_all, snapshot.findings)

    # 3. Confirmed Findings
    ws_conf = wb.create_sheet("Confirmed Findings")
    confirmed = [d for d in snapshot.findings if d.finding.verification_status == VerificationStatus.CONFIRMED]
    _write_findings_sheet(ws_conf, confirmed)

    # 4. Unverified Findings
    ws_unv = wb.create_sheet("Unverified Findings")
    unverified = [d for d in snapshot.findings if d.finding.verification_status == VerificationStatus.UNVERIFIED]
    _write_findings_sheet(ws_unv, unverified)

    # 5. Skipped Checks
    ws_skip = wb.create_sheet("Skipped Checks")
    ws_skip.append(["Rule ID", "Rule Name", "Rule Version", "Severity", "Applicable Scope", "Skip Reason"])
    for cell in ws_skip[1]:
        cell.font = Font(bold=True)
    for rs in snapshot.rule_summaries:
        if rs.status == "skipped":
            ws_skip.append([rs.rule_id, rs.rule_name, rs.rule_version, rs.severity.value, rs.applicable_scope, rs.skip_reason or ""])

    # 5b. Rule Summary (all rules including 0-finding rules and provisional standards metadata)
    sev_map = {"critical": "Critical", "high": "Major", "medium": "Minor", "low": "Advisory", "info": "Advisory"}
    ws_rules = wb.create_sheet("Rule Summary")
    ws_rules.append([
        "Rule ID",
        "Rule Name",
        "Rule Version",
        "Severity",
        "Standard Reference",
        "Clause Number",
        "Verification Status",
        "Execution Status",
        "Findings Count",
        "Skip Reason",
    ])
    for cell in ws_rules[1]:
        cell.font = Font(bold=True)
    for rs in snapshot.rule_summaries:
        ws_rules.append([
            rs.rule_id,
            rs.rule_name,
            rs.rule_version,
            sev_map.get(rs.severity.value.lower(), rs.severity.value),
            rs.standard_reference or "",
            rs.clause_number or "",
            rs.standards_verification_status,
            rs.status,
            rs.findings_count,
            rs.skip_reason or "",
        ])

    # 6. Officer Decisions
    ws_dec = wb.create_sheet("Officer Decisions")
    ws_dec.append(["Finding ID", "Rule ID", "Verification Status", "Officer Decision", "Reviewer", "Reason / Remarks", "Updated At (UTC)", "Correction Count"])
    for cell in ws_dec[1]:
        cell.font = Font(bold=True)
    for d in snapshot.findings:
        ws_dec.append([
            d.finding.finding_id,
            d.finding.rule_id,
            d.finding.verification_status.value,
            d.finding.officer_decision.value,
            d.latest_reviewer or "",
            d.latest_reason or "",
            d.updated_at_utc.isoformat() if d.updated_at_utc else "",
            d.correction_count,
        ])

    # 7. Audit History
    ws_aud = wb.create_sheet("Audit History")
    ws_aud.append(["Audit ID", "Finding ID", "Previous State", "New State", "Action", "Reviewer", "Reason or Remarks", "Timestamp (UTC)"])
    for cell in ws_aud[1]:
        cell.font = Font(bold=True)
    for a in snapshot.audit_history:
        ws_aud.append([
            a.audit_id,
            a.finding_id,
            a.previous_state.value,
            a.new_state.value,
            a.action,
            a.reviewer,
            a.reason_or_remarks or "",
            a.timestamp_utc.isoformat(),
        ])

    # 8. Extraction & Inventory Summary
    ws_ext = wb.create_sheet("Extraction Summary")
    ws_ext.append(["Metric", "Value"])
    for cell in ws_ext[1]:
        cell.font = Font(bold=True)
    for k, v in (snapshot.inventory_summary or {}).items():
        ws_ext.append([f"inventory.{k}", _stringify(v)])
    for k, v in (snapshot.extraction_summary or {}).items():
        ws_ext.append([f"extraction.{k}", _stringify(v)])

    # 9. Formula Error Groups
    ws_feg = wb.create_sheet("Formula Error Groups")
    ws_feg.append(["Group ID", "Group Type", "Member Count", "Workbooks", "Error Types", "Officer Decision", "Reviewer", "Notes"])
    for cell in ws_feg[1]:
        cell.font = Font(bold=True)
    for fg in snapshot.formula_error_groups:
        ws_feg.append([
            fg.get("group_id", ""),
            fg.get("group_type", ""),
            fg.get("member_count", 0),
            ", ".join(fg.get("workbooks") or []),
            ", ".join(fg.get("error_types") or []),
            fg.get("review_decision", "pending_review"),
            fg.get("reviewer") or "",
            fg.get("review_notes") or "",
        ])

    # 10. Formula Error Review Evidence
    ws_fev = wb.create_sheet("Formula Error Review Evidence")
    ws_fev.append(["Group ID", "Review ID", "Decision", "Evidence Changed", "Diff Fields", "Partial Snapshot", "Root Candidates", "Dependency Members", "Edges", "Updated At (UTC)"])
    for cell in ws_fev[1]:
        cell.font = Font(bold=True)
    for fg in snapshot.formula_error_groups:
        snap = fg.get("evidence_snapshot")
        if snap is None:
            continue
        ws_fev.append([
            fg.get("group_id", ""),
            fg.get("review_id") or "",
            fg.get("review_decision", ""),
            "Unavailable" if fg.get("evidence_changed") is None else str(fg.get("evidence_changed")),
            ", ".join(fg.get("evidence_diff_fields") or []),
            str(bool(fg.get("is_partial"))),
            len(snap.get("root_candidates") or []),
            len(snap.get("dependency_members") or []),
            len(snap.get("dependency_edges") or []),
            fg.get("updated_at_utc") or "",
        ])

    # 11. Formula Error Review History
    ws_feh = wb.create_sheet("Formula Error Review History")
    ws_feh.append(["History ID", "Review ID", "Group ID", "Previous Decision", "New Decision", "Notes", "Reviewer", "Changed At (UTC)"])
    for cell in ws_feh[1]:
        cell.font = Font(bold=True)
    for h in snapshot.formula_error_review_history:
        ws_feh.append([
            h.get("history_id", ""),
            h.get("review_id", ""),
            h.get("group_id", ""),
            h.get("previous_decision") or "",
            h.get("new_decision", ""),
            h.get("notes") or "",
            h.get("reviewer") or "",
            h.get("changed_at_utc", ""),
        ])

    for ws in wb.worksheets:
        if ws.title != "Executive Summary":
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions

    wb.save(xlsx_path)

    return ExportMetadata(
        export_type="xlsx",
        file_path=str(xlsx_path),
        file_size_bytes=xlsx_path.stat().st_size,
        generated_at_utc=now_utc,
        validation_run_id=run_id,
        total_findings_included=len(snapshot.findings),
        demo_mode_active=snapshot.demo_mode_active,
        cached_data_timestamp_utc=snapshot.validation_run.executed_at_utc if snapshot.validation_run else None,
    )
