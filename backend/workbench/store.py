"""SQLite persistence layer for findings, officer reviews, audit trail, and corrections."""

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

from backend.validation.models import (
    OfficerDecision,
    Severity,
    ValidationFinding,
    ValidationRunReport,
    VerificationStatus,
)
from backend.workbench.models import (
    AuditEntry,
    DashboardSummary,
    FindingDetailResponse,
    ManualCorrectionRecord,
)


class WorkbenchStore:
    """Lightweight SQLite store preserving officer decisions across re-runs and restarts."""

    def __init__(self, processed_data_dir: Path) -> None:
        self.processed_data_dir = processed_data_dir.resolve()
        self.processed_data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.processed_data_dir / "vistaar_workbench.db"
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS findings (
                    finding_id TEXT PRIMARY KEY,
                    rule_id TEXT NOT NULL,
                    rule_version TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    verification_status TEXT NOT NULL,
                    officer_decision TEXT NOT NULL DEFAULT 'pending',
                    latest_reviewer TEXT,
                    latest_reason TEXT,
                    updated_at_utc TEXT,
                    payload_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_findings_rule ON findings(rule_id);
                CREATE INDEX IF NOT EXISTS idx_findings_decision ON findings(officer_decision);

                CREATE TABLE IF NOT EXISTS rule_runs (
                    rule_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    skip_reason TEXT,
                    findings_count INTEGER NOT NULL DEFAULT 0,
                    updated_at_utc TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_trail (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    audit_id TEXT UNIQUE NOT NULL,
                    finding_id TEXT NOT NULL,
                    previous_state TEXT NOT NULL,
                    new_state TEXT NOT NULL,
                    action TEXT NOT NULL,
                    reviewer TEXT NOT NULL,
                    reason_or_remarks TEXT,
                    timestamp_utc TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_audit_finding ON audit_trail(finding_id);

                CREATE TABLE IF NOT EXISTS manual_corrections (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    correction_id TEXT UNIQUE NOT NULL,
                    finding_id TEXT NOT NULL,
                    field_name TEXT NOT NULL,
                    original_value_json TEXT NOT NULL,
                    corrected_value_json TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    source_reference TEXT NOT NULL,
                    reviewer TEXT NOT NULL,
                    timestamp_utc TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_corr_finding ON manual_corrections(finding_id);
                """
            )

    def ensure_hydrated(self) -> None:
        """Auto-load Phase 4 validation_report.json if DB has no rule runs yet."""
        with self._connect() as conn:
            cnt = conn.execute("SELECT COUNT(*) FROM rule_runs").fetchone()[0]
        if cnt > 0:
            return
        report_path = self.processed_data_dir / "validation" / "validation_report.json"
        if report_path.exists():
            try:
                report = ValidationRunReport.model_validate_json(report_path.read_text(encoding="utf-8"))
                self.sync_validation_report(report)
            except Exception:
                # Corrupted validation_report.json is surfaced by SnapshotError / demo_status warnings
                pass

    def sync_validation_report(self, report: ValidationRunReport) -> None:
        """Upsert findings for executed rules while preserving existing officer decisions."""
        now_iso = datetime.now(timezone.utc).isoformat()
        executed_rule_ids = [rs.rule_id for rs in report.rule_summaries if rs.status == "executed"]

        with self._connect() as conn:
            for rs in report.rule_summaries:
                conn.execute(
                    """
                    INSERT INTO rule_runs (rule_id, status, skip_reason, findings_count, updated_at_utc)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(rule_id) DO UPDATE SET
                        status=excluded.status,
                        skip_reason=excluded.skip_reason,
                        findings_count=excluded.findings_count,
                        updated_at_utc=excluded.updated_at_utc
                    """,
                    (rs.rule_id, rs.status, rs.skip_reason, rs.findings_count, now_iso),
                )

            if executed_rule_ids:
                placeholders = ",".join("?" for _ in executed_rule_ids)
                existing_reviews = {
                    row["finding_id"]: (
                        row["officer_decision"],
                        row["latest_reviewer"],
                        row["latest_reason"],
                        row["updated_at_utc"],
                    )
                    for row in conn.execute(
                        f"SELECT finding_id, officer_decision, latest_reviewer, latest_reason, updated_at_utc FROM findings WHERE rule_id IN ({placeholders})",
                        executed_rule_ids,
                    ).fetchall()
                }
                conn.execute(
                    f"DELETE FROM findings WHERE rule_id IN ({placeholders})",
                    executed_rule_ids,
                )
            else:
                existing_reviews = {}

            for f in report.findings:
                prev = existing_reviews.get(f.finding_id)
                decision = prev[0] if prev else f.officer_decision.value
                reviewer = prev[1] if prev else None
                reason = prev[2] if prev else None
                updated = prev[3] if prev else None
                f_copy = f.model_copy(update={"officer_decision": OfficerDecision(decision)})
                conn.execute(
                    """
                    INSERT INTO findings (
                        finding_id, rule_id, rule_version, severity, verification_status,
                        officer_decision, latest_reviewer, latest_reason, updated_at_utc, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f.finding_id,
                        f.rule_id,
                        f.rule_version,
                        f.severity.value,
                        f.verification_status.value,
                        decision,
                        reviewer,
                        reason,
                        updated,
                        f_copy.model_dump_json(),
                    ),
                )

    def list_findings(
        self,
        *,
        rule_id: str | None = None,
        severity: Severity | None = None,
        verification_status: VerificationStatus | None = None,
        officer_decision: OfficerDecision | None = None,
    ) -> list[FindingDetailResponse]:
        self.ensure_hydrated()
        clauses: list[str] = []
        params: list[str] = []
        if rule_id is not None:
            clauses.append("f.rule_id = ?")
            params.append(rule_id)
        if severity is not None:
            clauses.append("f.severity = ?")
            params.append(severity.value)
        if verification_status is not None:
            clauses.append("f.verification_status = ?")
            params.append(verification_status.value)
        if officer_decision is not None:
            clauses.append("f.officer_decision = ?")
            params.append(officer_decision.value)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT f.*, (SELECT COUNT(*) FROM manual_corrections mc WHERE mc.finding_id = f.finding_id) AS corr_count
            FROM findings f
            {where}
            ORDER BY f.rule_id, f.finding_id
        """
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_detail(r) for r in rows]

    def get_finding(self, finding_id: str) -> FindingDetailResponse | None:
        self.ensure_hydrated()
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT f.*, (SELECT COUNT(*) FROM manual_corrections mc WHERE mc.finding_id = f.finding_id) AS corr_count
                FROM findings f
                WHERE f.finding_id = ?
                """,
                (finding_id,),
            ).fetchone()
        return self._row_to_detail(row) if row else None

    def _row_to_detail(self, row: sqlite3.Row) -> FindingDetailResponse:
        finding = ValidationFinding.model_validate_json(row["payload_json"])
        finding = finding.model_copy(update={"officer_decision": OfficerDecision(row["officer_decision"])})
        return FindingDetailResponse(
            finding=finding,
            latest_reviewer=row["latest_reviewer"],
            latest_reason=row["latest_reason"],
            updated_at_utc=datetime.fromisoformat(row["updated_at_utc"]) if row["updated_at_utc"] else None,
            correction_count=row["corr_count"],
        )

    def update_finding_decision(
        self,
        *,
        finding_id: str,
        previous_state: OfficerDecision,
        new_state: OfficerDecision,
        action: str,
        reviewer: str,
        reason_or_remarks: str | None,
    ) -> FindingDetailResponse:
        now_iso = datetime.now(timezone.utc).isoformat()
        audit_id = f"aud_{uuid4().hex[:12]}"
        with self._connect() as conn:
            row = conn.execute("SELECT payload_json FROM findings WHERE finding_id = ?", (finding_id,)).fetchone()
            if row is None:
                raise KeyError(finding_id)
            finding = ValidationFinding.model_validate_json(row["payload_json"]).model_copy(
                update={"officer_decision": new_state}
            )
            conn.execute(
                """
                UPDATE findings
                SET officer_decision = ?, latest_reviewer = ?, latest_reason = ?, updated_at_utc = ?, payload_json = ?
                WHERE finding_id = ?
                """,
                (new_state.value, reviewer, reason_or_remarks, now_iso, finding.model_dump_json(), finding_id),
            )
            conn.execute(
                """
                INSERT INTO audit_trail (audit_id, finding_id, previous_state, new_state, action, reviewer, reason_or_remarks, timestamp_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (audit_id, finding_id, previous_state.value, new_state.value, action, reviewer, reason_or_remarks, now_iso),
            )
        updated = self.get_finding(finding_id)
        assert updated is not None
        return updated

    def get_audit_trail(self, finding_id: str) -> list[AuditEntry]:
        self.ensure_hydrated()
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_trail WHERE finding_id = ? ORDER BY seq ASC",
                (finding_id,),
            ).fetchall()
        return [
            AuditEntry(
                audit_id=r["audit_id"],
                finding_id=r["finding_id"],
                previous_state=OfficerDecision(r["previous_state"]),
                new_state=OfficerDecision(r["new_state"]),
                action=r["action"],
                reviewer=r["reviewer"],
                reason_or_remarks=r["reason_or_remarks"],
                timestamp_utc=datetime.fromisoformat(r["timestamp_utc"]),
            )
            for r in rows
        ]

    def record_manual_correction(
        self,
        *,
        finding_id: str,
        field_name: str,
        original_value: object,
        corrected_value: object,
        reason: str,
        source_reference: str,
        reviewer: str,
    ) -> ManualCorrectionRecord:
        now_iso = datetime.now(timezone.utc).isoformat()
        corr_id = f"corr_{uuid4().hex[:12]}"
        audit_id = f"aud_{uuid4().hex[:12]}"
        detail = self.get_finding(finding_id)
        if detail is None:
            raise KeyError(finding_id)
        curr_state = detail.finding.officer_decision

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO manual_corrections (
                    correction_id, finding_id, field_name, original_value_json,
                    corrected_value_json, reason, source_reference, reviewer, timestamp_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    corr_id,
                    finding_id,
                    field_name,
                    json.dumps(original_value),
                    json.dumps(corrected_value),
                    reason,
                    source_reference,
                    reviewer,
                    now_iso,
                ),
            )
            conn.execute(
                """
                INSERT INTO audit_trail (audit_id, finding_id, previous_state, new_state, action, reviewer, reason_or_remarks, timestamp_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    audit_id,
                    finding_id,
                    curr_state.value,
                    curr_state.value,
                    "manual_correction",
                    reviewer,
                    f"{field_name}: {original_value} -> {corrected_value} ({reason})",
                    now_iso,
                ),
            )

        return ManualCorrectionRecord(
            correction_id=corr_id,
            finding_id=finding_id,
            field_name=field_name,
            original_value=original_value,
            corrected_value=corrected_value,
            reason=reason,
            source_reference=source_reference,
            reviewer=reviewer,
            timestamp_utc=datetime.fromisoformat(now_iso),
        )

    def get_corrections(self, finding_id: str) -> list[ManualCorrectionRecord]:
        self.ensure_hydrated()
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM manual_corrections WHERE finding_id = ? ORDER BY seq ASC",
                (finding_id,),
            ).fetchall()
        return [
            ManualCorrectionRecord(
                correction_id=r["correction_id"],
                finding_id=r["finding_id"],
                field_name=r["field_name"],
                original_value=json.loads(r["original_value_json"]),
                corrected_value=json.loads(r["corrected_value_json"]),
                reason=r["reason"],
                source_reference=r["source_reference"],
                reviewer=r["reviewer"],
                timestamp_utc=datetime.fromisoformat(r["timestamp_utc"]),
            )
            for r in rows
        ]

    def get_all_audit_entries(self) -> list[AuditEntry]:
        """Return the complete append-only audit trail without modifying any records."""
        self.ensure_hydrated()
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM audit_trail ORDER BY seq ASC").fetchall()
        return [
            AuditEntry(
                audit_id=r["audit_id"],
                finding_id=r["finding_id"],
                previous_state=OfficerDecision(r["previous_state"]),
                new_state=OfficerDecision(r["new_state"]),
                action=r["action"],
                reviewer=r["reviewer"],
                reason_or_remarks=r["reason_or_remarks"],
                timestamp_utc=datetime.fromisoformat(r["timestamp_utc"]),
            )
            for r in rows
        ]

    def get_all_corrections(self) -> list[ManualCorrectionRecord]:
        """Return all recorded manual corrections without modifying any records."""
        self.ensure_hydrated()
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM manual_corrections ORDER BY seq ASC").fetchall()
        return [
            ManualCorrectionRecord(
                correction_id=r["correction_id"],
                finding_id=r["finding_id"],
                field_name=r["field_name"],
                original_value=json.loads(r["original_value_json"]),
                corrected_value=json.loads(r["corrected_value_json"]),
                reason=r["reason"],
                source_reference=r["source_reference"],
                reviewer=r["reviewer"],
                timestamp_utc=datetime.fromisoformat(r["timestamp_utc"]),
            )
            for r in rows
        ]

    def reset_demo_reviews(self) -> tuple[int, int, int]:
        """Reset all officer decisions to pending and clear demo audit/corrections."""
        self.ensure_hydrated()
        with self._connect() as conn:
            aud_cnt = conn.execute("SELECT COUNT(*) FROM audit_trail").fetchone()[0]
            corr_cnt = conn.execute("SELECT COUNT(*) FROM manual_corrections").fetchone()[0]
            rows = conn.execute("SELECT finding_id, payload_json FROM findings").fetchall()
            for r in rows:
                f = ValidationFinding.model_validate_json(r["payload_json"]).model_copy(
                    update={"officer_decision": OfficerDecision.PENDING}
                )
                conn.execute(
                    """
                    UPDATE findings
                    SET officer_decision = 'pending', latest_reviewer = NULL, latest_reason = NULL, updated_at_utc = NULL, payload_json = ?
                    WHERE finding_id = ?
                    """,
                    (f.model_dump_json(), r["finding_id"]),
                )
            conn.execute("DELETE FROM audit_trail")
            conn.execute("DELETE FROM manual_corrections")
        return len(rows), aud_cnt, corr_cnt

    def get_dashboard_summary(self) -> DashboardSummary:
        self.ensure_hydrated()
        with self._connect() as conn:
            findings = conn.execute(
                "SELECT severity, verification_status, officer_decision FROM findings"
            ).fetchall()
            skipped = conn.execute(
                "SELECT rule_id FROM rule_runs WHERE status = 'skipped' ORDER BY rule_id"
            ).fetchall()
            corr_cnt = conn.execute("SELECT COUNT(*) FROM manual_corrections").fetchone()[0]
            aud_cnt = conn.execute("SELECT COUNT(*) FROM audit_trail").fetchone()[0]

        sev_counts: dict[str, int] = {}
        conf_cnt = 0
        unv_cnt = 0
        pend_cnt = 0
        acc_cnt = 0
        rej_cnt = 0
        inv_cnt = 0

        for r in findings:
            s = r["severity"]
            sev_counts[s] = sev_counts.get(s, 0) + 1
            if r["verification_status"] == VerificationStatus.CONFIRMED.value:
                conf_cnt += 1
            elif r["verification_status"] == VerificationStatus.UNVERIFIED.value:
                unv_cnt += 1

            dec = r["officer_decision"]
            if dec == OfficerDecision.PENDING.value:
                pend_cnt += 1
            elif dec == OfficerDecision.ACCEPTED.value:
                acc_cnt += 1
            elif dec == OfficerDecision.REJECTED.value:
                rej_cnt += 1
            elif dec == OfficerDecision.INVESTIGATING.value:
                inv_cnt += 1

        return DashboardSummary(
            total_findings=len(findings),
            findings_by_severity=dict(sorted(sev_counts.items())),
            confirmed_findings=conf_cnt,
            unverified_findings=unv_cnt,
            pending_review=pend_cnt,
            accepted_findings=acc_cnt,
            rejected_findings=rej_cnt,
            investigating_findings=inv_cnt,
            skipped_validation_checks=len(skipped),
            skipped_rule_ids=[r["rule_id"] for r in skipped],
            total_manual_corrections=corr_cnt,
            total_audit_entries=aud_cnt,
        )
