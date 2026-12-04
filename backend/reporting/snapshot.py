"""Consistent snapshot builder for reporting, audit exports, and demo mode."""

import json
from pathlib import Path

from backend.normalization.models import NormalizationSummary
from backend.reporting.models import ReportSnapshot
from backend.validation.models import ValidationRunReport
from backend.workbench import WorkbenchStore


class SnapshotError(RuntimeError):
    """Raised when cached processed outputs are missing or corrupted."""


def load_validation_run_safe(processed_data_dir: Path) -> ValidationRunReport | None:
    """Load validation_report.json safely, raising SnapshotError if corrupted."""
    report_path = processed_data_dir.resolve() / "validation" / "validation_report.json"
    if not report_path.exists():
        return None
    try:
        return ValidationRunReport.model_validate_json(report_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise SnapshotError(f"Corrupted validation_report.json: {exc}") from exc


def build_report_snapshot(
    processed_data_dir: Path,
    store: WorkbenchStore,
    *,
    demo_mode: bool = False,
    expected_run_id: str | None = None,
) -> ReportSnapshot:
    """Assemble a consistent point-in-time snapshot for exports.

    Verifies that `expected_run_id` (if provided) matches the cached
    validation_report.json to avoid silently mixing runs.
    """
    resolved = processed_data_dir.resolve()
    val_run = load_validation_run_safe(resolved)
    if expected_run_id is not None:
        if val_run is None:
            raise SnapshotError(
                f"Validation run '{expected_run_id}' not found: no cached validation_report.json."
            )
        if val_run.run_id != expected_run_id:
            raise SnapshotError(
                f"Validation run mismatch: requested '{expected_run_id}', "
                f"but cached report is '{val_run.run_id}'."
            )

    project_name = "NH-753B (GJ/MH Border – Sagbara – Dediapada – Netrang)"
    norm_path = resolved / "normalized" / "summary.json"
    if norm_path.exists():
        try:
            norm = NormalizationSummary.model_validate_json(norm_path.read_text(encoding="utf-8"))
            project_name = f"{norm.project_alignment.highway_number} — {norm.project_alignment.project_name}"
        except Exception:
            pass

    findings = store.list_findings()
    dashboard = store.get_dashboard_summary()
    audit_history = store.get_all_audit_entries()
    corrections = store.get_all_corrections()

    inventory_summary: dict = {}
    inv_path = resolved / "inventory.json"
    if inv_path.is_file():
        try:
            inv_data = json.loads(inv_path.read_text(encoding="utf-8"))
            inventory_summary = {
                "total_files": inv_data.get("total_files", 0),
                "total_size_mb": inv_data.get("total_size_mb", 0),
                "counts_by_format": inv_data.get("counts_by_format", {}),
            }
        except Exception:
            pass

    extraction_summary: dict = {}
    ext_path = resolved / "extraction_summary.json"
    if ext_path.is_file():
        try:
            extraction_summary = json.loads(ext_path.read_text(encoding="utf-8"))
        except Exception:
            pass

    formula_error_groups: list[dict] = []
    formula_error_review_history: list[dict] = []

    # 1. Load current formula-error groups independently
    current_groups: list[dict] = []
    feg_path = resolved / "audits" / "formula_error_groups.json"
    if feg_path.is_file():
        try:
            raw_groups = json.loads(feg_path.read_text(encoding="utf-8"))
            if isinstance(raw_groups, list):
                current_groups = raw_groups
        except Exception:
            current_groups = []

    # 2. Load historical reviews and history from SQLite independently
    reviews_by_gid: dict[str, dict] = {}
    db_path = resolved / "vistaar_workbench.db"
    if db_path.is_file():
        import sqlite3
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(
                "SELECT review_id, group_id, decision, notes, reviewer, updated_at_utc, evidence_snapshot FROM formula_group_reviews ORDER BY updated_at_utc DESC"
            ).fetchall()
            for r in rows:
                if r["group_id"] not in reviews_by_gid:
                    reviews_by_gid[r["group_id"]] = dict(r)
            hist_rows = conn.execute(
                "SELECT history_id, review_id, group_id, previous_decision, new_decision, notes, reviewer, changed_at_utc FROM formula_group_review_history ORDER BY changed_at_utc DESC"
            ).fetchall()
            formula_error_review_history = [dict(h) for h in hist_rows]
        except sqlite3.OperationalError:
            pass
        finally:
            conn.close()

    # 3. Merge current groups + historical reviews (preserving reviews even if current artifact is missing)
    from backend.api.routes.formula_errors import _build_evidence_snapshot

    seen_gids: set[str] = set()
    for g in current_groups:
        gid = g.get("group_id", "")
        seen_gids.add(gid)
        rev = reviews_by_gid.get(gid)
        snap = json.loads(rev["evidence_snapshot"]) if (rev and rev.get("evidence_snapshot")) else None
        current_snap = _build_evidence_snapshot(g)
        diff_fields = (
            [k for k in current_snap if snap.get(k) != current_snap.get(k)]
            if snap is not None
            else []
        )
        evidence_changed = (len(diff_fields) > 0) if snap is not None else None
        formula_error_groups.append({
            "group_id": gid,
            "group_type": g.get("group_type", ""),
            "member_count": g.get("member_count", 0),
            "workbooks": g.get("workbooks", []),
            "error_types": g.get("error_types", []),
            "review_id": rev["review_id"] if rev else None,
            "review_decision": rev["decision"] if rev else "pending_review",
            "review_notes": rev["notes"] if rev else "",
            "reviewer": rev["reviewer"] if rev else None,
            "updated_at_utc": rev["updated_at_utc"] if rev else None,
            "evidence_snapshot": snap,
            "evidence_changed": evidence_changed,
            "evidence_diff_fields": diff_fields,
            "is_partial": bool(snap.get("is_partial")) if snap else False,
        })

    for gid, rev in reviews_by_gid.items():
        if gid in seen_gids:
            continue
        snap = json.loads(rev["evidence_snapshot"]) if rev.get("evidence_snapshot") else None
        formula_error_groups.append({
            "group_id": gid,
            "group_type": (snap or {}).get("group_type", ""),
            "member_count": (snap or {}).get("member_count", 0),
            "workbooks": (snap or {}).get("workbooks", []),
            "error_types": (snap or {}).get("error_types", []),
            "review_id": rev["review_id"],
            "review_decision": rev["decision"],
            "review_notes": rev["notes"] or "",
            "reviewer": rev["reviewer"],
            "updated_at_utc": rev["updated_at_utc"],
            "evidence_snapshot": snap,
            "evidence_changed": None,
            "evidence_diff_fields": [],
            "is_partial": bool(snap.get("is_partial")) if snap else False,
        })

    return ReportSnapshot(
        validation_run=val_run,
        rule_summaries=val_run.rule_summaries if val_run else [],
        findings=findings,
        audit_history=audit_history,
        corrections=corrections,
        dashboard=dashboard,
        project_name=project_name,
        demo_mode_active=demo_mode,
        inventory_summary=inventory_summary,
        extraction_summary=extraction_summary,
        formula_error_groups=formula_error_groups,
        formula_error_review_history=formula_error_review_history,
    )
