"""Professional PDF DPR Validation Report generator using PyMuPDF Story."""

from datetime import datetime, timezone
import html
import json
from pathlib import Path
import pymupdf

from backend.reporting.models import ExportMetadata, ReportSnapshot
from backend.validation.models import VerificationStatus


def _esc(val: object) -> str:
    if val is None:
        return "—"
    if isinstance(val, (dict, list)):
        s = json.dumps(val, ensure_ascii=False)
    else:
        s = str(val)
    return html.escape(s)


def _format_sources(detail) -> str:
    if not detail.finding.source_documents:
        return "—"
    parts = [f"{ref.file_name} ({ref.reference})" for ref in detail.finding.source_documents[:3]]
    if len(detail.finding.source_documents) > 3:
        parts.append(f"+{len(detail.finding.source_documents) - 3} more")
    return "; ".join(parts)


def _findings_table_html(details: list, section_title: str, empty_msg: str) -> str:
    if not details:
        return f"<h2>{_esc(section_title)}</h2><p><em>{_esc(empty_msg)}</em></p>"

    rows = []
    for d in details:
        f = d.finding
        rows.append(
            f"<tr>"
            f"<td><b>{_esc(f.finding_id)}</b><br/><span class='muted'>{_esc(f.rule_id)} v{_esc(f.rule_version)}</span></td>"
            f"<td>{_esc(f.severity.value.upper())}</td>"
            f"<td>{_esc(f.verification_status.value)}</td>"
            f"<td>{_esc(_format_sources(d))}</td>"
            f"<td><b>Ext:</b> {_esc(f.extracted_value)}<br/><b>Cmp:</b> {_esc(f.comparison_value)}</td>"
            f"<td>{_esc(f.explanation)}<br/><i>Action:</i> {_esc(f.suggested_officer_action)}</td>"
            f"<td><b>{_esc(f.officer_decision.value)}</b><br/>{_esc(d.latest_reviewer or '')}<br/>{_esc(d.latest_reason or '')}</td>"
            f"</tr>"
        )
    return (
        f"<h2>{_esc(section_title)} ({len(details)})</h2>"
        "<table>"
        "<thead><tr>"
        "<th>Finding / Rule</th><th>Severity</th><th>Status</th><th>Source Ref</th>"
        "<th>Extracted vs Comparison</th><th>Explanation & Suggested Action</th><th>Officer Decision & Remarks</th>"
        "</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody>"
        "</table>"
    )


def _severity_label(sev: str) -> str:
    s = sev.lower()
    if s == "critical":
        return "Critical"
    if s in ("major", "high"):
        return "Major"
    if s in ("minor", "medium"):
        return "Minor"
    return "Advisory"


def generate_pdf_report(snapshot: ReportSnapshot, output_dir: Path) -> ExportMetadata:
    """Render a multi-page PDF DPR validation report and return ExportMetadata."""
    out_dir = output_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    run_id = snapshot.validation_run.run_id if snapshot.validation_run else "no_run"
    pdf_path = out_dir / f"vistaar_validation_report_{run_id}.pdf"
    now_utc = datetime.now(timezone.utc)

    confirmed = [d for d in snapshot.findings if d.finding.verification_status == VerificationStatus.CONFIRMED]
    unverified = [d for d in snapshot.findings if d.finding.verification_status == VerificationStatus.UNVERIFIED]
    skipped = [rs for rs in snapshot.rule_summaries if rs.status == "skipped"]

    sev_rows = "".join(
        f"<tr><td>{_esc(k.upper())}</td><td>{v}</td></tr>"
        for k, v in snapshot.dashboard.findings_by_severity.items()
    ) or "<tr><td colspan='2'>None</td></tr>"

    skipped_rows = "".join(
        f"<tr><td><b>{_esc(s.rule_id)}</b></td><td>{_esc(s.rule_name)}</td><td>{_esc(s.skip_reason)}</td></tr>"
        for s in skipped
    ) or "<tr><td colspan='3'>No skipped validation checks.</td></tr>"

    rule_rows = "".join(
        f"<tr><td><b>{_esc(rs.rule_id)}</b></td><td>{_esc(rs.rule_name)}</td>"
        f"<td>{_esc(_severity_label(rs.severity.value))}</td>"
        f"<td>{_esc(rs.standard_reference or 'NHAI DPR')}</td>"
        f"<td>{_esc(rs.clause_number or '—')}</td>"
        f"<td>{_esc(rs.standards_verification_status)}</td>"
        f"<td>{_esc(rs.status)}</td><td>{rs.findings_count}</td></tr>"
        for rs in snapshot.rule_summaries
    ) or "<tr><td colspan='8'>No rule execution summaries available.</td></tr>"

    demo_banner = (
        f"<p class='banner'><b>CACHED DEMO MODE ACTIVE</b> — Cached Validation Run: {_esc(run_id)} | "
        f"Generated At: {_esc(snapshot.validation_run.executed_at_utc.isoformat() if snapshot.validation_run else 'N/A')}</p>"
        if snapshot.demo_mode_active
        else ""
    )

    html_content = f"""
    <html>
    <head>
    <style>
      body {{ font-family: sans-serif; font-size: 8.5pt; color: #1f2937; }}
      h1 {{ font-size: 16pt; color: #0f172a; margin-bottom: 4pt; }}
      h2 {{ font-size: 11.5pt; color: #1e3a8a; margin-top: 14pt; margin-bottom: 4pt; border-bottom: 1px solid #cbd5e1; }}
      p {{ margin: 3pt 0; }}
      .muted {{ color: #64748b; font-size: 7.5pt; }}
      .banner {{ background-color: #fef3c7; border: 1px solid #f59e0b; padding: 5pt; margin: 6pt 0; }}
      table {{ width: 100%; border-collapse: collapse; margin-top: 4pt; margin-bottom: 10pt; }}
      th, td {{ border: 0.5pt solid #cbd5e1; padding: 3.5pt; vertical-align: top; text-align: left; font-size: 7.5pt; }}
      th {{ background-color: #f1f5f9; font-weight: bold; }}
    </style>
    </head>
    <body>
      <h1>Vistaar — DPR Engineering Validation Report</h1>
      <p><b>Project:</b> {_esc(snapshot.project_name)}</p>
      <p><b>Validation Run ID:</b> {_esc(run_id)} | <b>Run Timestamp (UTC):</b> {_esc(snapshot.validation_run.executed_at_utc.isoformat() if snapshot.validation_run else 'N/A')} | <b>Report Generated (UTC):</b> {_esc(now_utc.isoformat())}</p>
      {demo_banner}

      <h2>Executive Summary</h2>
      <table>
        <tr><th>Total Findings</th><td>{snapshot.dashboard.total_findings}</td><th>Confirmed Findings</th><td>{snapshot.dashboard.confirmed_findings}</td></tr>
        <tr><th>Unverified Findings (Require Officer Review)</th><td>{snapshot.dashboard.unverified_findings}</td><th>Skipped Checks</th><td>{snapshot.dashboard.skipped_validation_checks}</td></tr>
        <tr><th>Pending Review</th><td>{snapshot.dashboard.pending_review}</td><th>Accepted / Rejected / Investigating</th><td>{snapshot.dashboard.accepted_findings} / {snapshot.dashboard.rejected_findings} / {snapshot.dashboard.investigating_findings}</td></tr>
      </table>

      <h2>Severity Distribution</h2>
      <table><thead><tr><th>Severity</th><th>Count</th></tr></thead><tbody>{sev_rows}</tbody></table>

      <h2>Rule Execution &amp; Standards Verification Summary</h2>
      <table><thead><tr><th>Rule ID</th><th>Rule Name</th><th>Severity</th><th>Standard</th><th>Clause</th><th>Verification Status</th><th>Execution</th><th>Findings</th></tr></thead><tbody>{rule_rows}</tbody></table>

      <h2>Skipped Validation Checks</h2>
      <table><thead><tr><th>Rule ID</th><th>Rule Name</th><th>Skip Reason</th></tr></thead><tbody>{skipped_rows}</tbody></table>
      <h2>Formula Error Groups ({len(snapshot.formula_error_groups)})</h2>
      <table><thead><tr><th>Group ID</th><th>Type</th><th>Members</th><th>Decision</th><th>Notes</th></tr></thead><tbody>{"".join(f"<tr><td>{_esc(g.get('group_id'))}</td><td>{_esc(g.get('group_type'))}</td><td>{_esc(g.get('member_count'))}</td><td>{_esc(g.get('review_decision'))}</td><td>{_esc(g.get('review_notes'))}</td></tr>" for g in snapshot.formula_error_groups[:50]) or "<tr><td colspan='5'>None</td></tr>"}</tbody></table>
      <h2>Formula Error Group Review Evidence</h2>
      <table><thead><tr><th>Group ID</th><th>Decision</th><th>Evidence Changed</th><th>Partial</th><th>Diff Fields</th></tr></thead><tbody>{"".join(f"<tr><td>{_esc(g.get('group_id'))}</td><td>{_esc(g.get('review_decision'))}</td><td>{'Unavailable' if g.get('evidence_changed') is None else _esc(g.get('evidence_changed'))}</td><td>{'Yes' if g.get('is_partial') else 'No'}</td><td>{_esc(', '.join(g.get('evidence_diff_fields') or []))}</td></tr>" for g in snapshot.formula_error_groups if g.get('evidence_snapshot') is not None) or "<tr><td colspan='5'>None</td></tr>"}</tbody></table>

      {_findings_table_html(confirmed, "Confirmed Findings", "No confirmed findings in this validation run.")}
      {_findings_table_html(unverified, "Unverified Findings (Not Confirmed Defects — Officer Review Required)", "No unverified findings in this validation run.")}
    </body>
    </html>
    """

    story = pymupdf.Story(html=html_content)
    writer = pymupdf.DocumentWriter(str(pdf_path))
    mediabox = pymupdf.paper_rect("a4-l")  # A4 Landscape for wide engineering tables
    where = mediabox + (28, 28, -28, -28)
    more = True
    while more:
        device = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(device, None)
        writer.end_page()
    writer.close()

    return ExportMetadata(
        export_type="pdf",
        file_path=str(pdf_path),
        file_size_bytes=pdf_path.stat().st_size,
        generated_at_utc=now_utc,
        validation_run_id=run_id,
        total_findings_included=len(snapshot.findings),
        demo_mode_active=snapshot.demo_mode_active,
        cached_data_timestamp_utc=snapshot.validation_run.executed_at_utc if snapshot.validation_run else None,
    )
