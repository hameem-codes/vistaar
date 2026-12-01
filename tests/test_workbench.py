"""Comprehensive tests for Phase 5 Officer Workbench backend, persistence, and revalidation."""

from datetime import datetime, timezone
import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.inventory.models import DocumentFormat
from backend.main import create_app
from backend.normalization.models import BoqItem, DocumentReference
from backend.provenance.models import SourceLocator
from backend.validation import (
    OfficerDecision,
    RuleExecutionSummary,
    Severity,
    ValidationFinding,
    ValidationRunReport,
    VerificationStatus,
)
from backend.workbench import WorkbenchStore


def _seed_workbench_fixture(proc_dir: Path) -> None:
    """Seed minimal extracted JSONL, normalized BOQ, and validation report in tmp_path."""
    docs_dir = proc_dir / "documents"
    norm_dir = proc_dir / "normalized"
    val_dir = proc_dir / "validation"
    docs_dir.mkdir(parents=True, exist_ok=True)
    norm_dir.mkdir(parents=True, exist_ok=True)
    val_dir.mkdir(parents=True, exist_ok=True)

    jsonl_path = docs_dir / "doc_cost.jsonl"
    jsonl_path.write_text(
        json.dumps({
            "document_id": "doc_cost",
            "file_name": "Cost.xlsx",
            "relative_path": "Cost.xlsx",
            "file_format": "xlsx",
            "reference": "sheet:Abs!A2",
            "content": {"value": "Excavation", "formula": None},
            "content_type": "cell",
            "extraction_method": "openpyxl_dual_read",
            "confidence": None,
            "extraction_status": "success",
            "source_locator": {"sheet": "Abs", "row": 2, "col": 1, "cell": "A2"},
        }) + "\n",
        encoding="utf-8",
    )

    manifest = {
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_documents": 1,
        "documents": {
            "doc_cost": {
                "document_id": "doc_cost",
                "file_name": "Cost.xlsx",
                "relative_path": "Cost.xlsx",
                "file_format": "xlsx",
                "category": "cost_estimate",
                "size_bytes": 100,
                "file_fingerprint": "fp1",
                "status": "success",
                "records_extracted": 1,
                "output_jsonl_path": str(jsonl_path),
                "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        },
    }
    (proc_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    ref = DocumentReference(
        document_id="doc_cost",
        file_name="Cost.xlsx",
        relative_path="Cost.xlsx",
        file_format=DocumentFormat.XLSX,
        reference="sheet:Abs!A2",
        source_locator=SourceLocator(sheet="Abs", row=2, col=1, cell="A2"),
    )
    boq_items = [
        BoqItem(
            boq_id="boq_1",
            item_description="Excavation",
            quantity=10.0,
            unit="cum",
            rate=50.0,
            amount=600.0,  # mismatch: expected 500.0
            section_name="Abs",
            source_refs=[ref],
        )
    ]
    (norm_dir / "boq_items.json").write_text(
        json.dumps([b.model_dump(mode="json") for b in boq_items]), encoding="utf-8"
    )

    report = ValidationRunReport(
        run_id="val_test",
        executed_at_utc=datetime.now(timezone.utc),
        processed_data_dir=str(proc_dir),
        total_rules=2,
        executed_rules=1,
        skipped_rules=1,
        total_findings=2,
        confirmed_findings=1,
        unverified_findings=1,
        evidence_coverage_pct=100.0,
        rule_summaries=[
            RuleExecutionSummary(
                rule_id="BQ001",
                rule_name="Quantity x Rate Arithmetic",
                rule_version="1.0.0",
                severity=Severity.HIGH,
                applicable_scope="boq",
                status="executed",
                findings_count=1,
                confirmed_count=1,
                findings_with_evidence_count=1,
            ),
            RuleExecutionSummary(
                rule_id="BQ003",
                rule_name="BOQ Quantity vs Schedule",
                rule_version="1.0.0",
                severity=Severity.MEDIUM,
                applicable_scope="boq",
                status="skipped",
                skip_reason="Not mapped",
            ),
        ],
        findings=[
            ValidationFinding(
                finding_id="BQ001_boq_1",
                rule_id="BQ001",
                rule_version="1.0.0",
                severity=Severity.HIGH,
                verification_status=VerificationStatus.CONFIRMED,
                source_documents=[ref],
                extracted_value={"quantity": 10.0, "rate": 50.0, "amount": 600.0},
                comparison_value=500.0,
                explanation="10 * 50 = 500 != 600",
                suggested_officer_action="Verify amount.",
            ),
            ValidationFinding(
                finding_id="XD001_ambig_1",
                rule_id="XD001",
                rule_version="1.0.0",
                severity=Severity.MEDIUM,
                verification_status=VerificationStatus.UNVERIFIED,
                source_documents=[ref],
                extracted_value="3X7m",
                comparison_value="2X7m",
                explanation="Ambiguous span.",
                suggested_officer_action="Inspect drawing.",
            ),
        ],
    )
    (val_dir / "validation_report.json").write_text(report.model_dump_json(), encoding="utf-8")


def test_findings_filtering_and_evidence_retrieval(tmp_path: Path) -> None:
    _seed_workbench_fixture(tmp_path)
    client = TestClient(create_app(Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)))

    all_resp = client.get("/api/v1/workbench/findings")
    assert all_resp.status_code == 200
    assert all_resp.json()["total_matching"] == 2
    assert all_resp.json()["counts_by_officer_decision"] == {"pending": 2}

    filtered = client.get("/api/v1/workbench/findings", params={"rule_id": "BQ001", "severity": "high"})
    assert filtered.status_code == 200
    assert filtered.json()["total_matching"] == 1

    ev = client.get("/api/v1/workbench/findings/BQ001_boq_1/evidence")
    assert ev.status_code == 200
    assert ev.json()["evidence_items"][0]["supporting_context"]["value"] == "Excavation"


def test_review_transitions_required_reasons_and_audit_trail(tmp_path: Path) -> None:
    _seed_workbench_fixture(tmp_path)
    client = TestClient(create_app(Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)))

    # Missing reason on accept -> 400
    bad_acc = client.post("/api/v1/workbench/findings/BQ001_boq_1/review", json={"action": "accept", "reviewer": "officer_1"})
    assert bad_acc.status_code == 400

    # Mark for investigation -> Accept
    inv = client.post(
        "/api/v1/workbench/findings/BQ001_boq_1/review",
        json={"action": "mark_for_investigation", "reviewer": "officer_1", "reason": "Checking sheet"},
    )
    assert inv.status_code == 200
    assert inv.json()["finding"]["officer_decision"] == "investigating"

    acc = client.post(
        "/api/v1/workbench/findings/BQ001_boq_1/review",
        json={"action": "accept", "reviewer": "officer_1", "reason": "Confirmed arithmetic error"},
    )
    assert acc.status_code == 200
    assert acc.json()["finding"]["officer_decision"] == "accepted"

    # Invalid direct transition ACCEPTED -> REJECTED -> 400
    bad_rej = client.post(
        "/api/v1/workbench/findings/BQ001_boq_1/review",
        json={"action": "reject", "reviewer": "officer_1", "reason": "Changed mind"},
    )
    assert bad_rej.status_code == 400

    # Audit trail has 2 append-only entries
    audit = client.get("/api/v1/workbench/findings/BQ001_boq_1/audit").json()
    assert len(audit) == 2
    assert audit[0]["previous_state"] == "pending"
    assert audit[0]["new_state"] == "investigating"
    assert audit[1]["previous_state"] == "investigating"
    assert audit[1]["new_state"] == "accepted"


def test_persistence_across_restart_and_revalidation(tmp_path: Path) -> None:
    _seed_workbench_fixture(tmp_path)
    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)

    client1 = TestClient(create_app(settings))
    client1.post(
        "/api/v1/workbench/findings/XD001_ambig_1/review",
        json={"action": "reject", "reviewer": "officer_2", "reason": "False positive on sheet boundary"},
    )

    # Simulate app restart with fresh TestClient + FastAPI instance
    client2 = TestClient(create_app(settings))
    detail = client2.get("/api/v1/workbench/findings/XD001_ambig_1").json()
    assert detail["finding"]["officer_decision"] == "rejected"
    assert detail["latest_reviewer"] == "officer_2"

    # Manual correction on BQ001_boq_1 + targeted revalidation of BQ001 only
    corr = client2.post(
        "/api/v1/workbench/findings/BQ001_boq_1/correct",
        json={
            "field_name": "amount",
            "corrected_value": 500.0,
            "reason": "Typo in rate*qty cell",
            "source_reference": "Cost.xlsx!Abs:row2",
            "reviewer": "officer_1",
            "revalidate": True,
        },
    )
    assert corr.status_code == 200
    assert corr.json()["revalidated_rule_id"] == "BQ001"
    assert corr.json()["revalidation_findings_count"] == 0
    assert corr.json()["updated_finding"] is None  # Resolved!

    # Unrelated finding XD001_ambig_1 and its rejected decision remain intact
    xd_after = client2.get("/api/v1/workbench/findings/XD001_ambig_1").json()
    assert xd_after["finding"]["officer_decision"] == "rejected"

    # Normalized JSON on disk was NOT mutated
    disk_boq = json.loads((tmp_path / "normalized" / "boq_items.json").read_text(encoding="utf-8"))
    assert disk_boq[0]["amount"] == 600.0

    # Dashboard reflects updated state
    dash = client2.get("/api/v1/workbench/dashboard").json()
    assert dash["total_findings"] == 1
    assert dash["rejected_findings"] == 1
    assert dash["skipped_validation_checks"] == 1
    assert dash["total_manual_corrections"] == 1
