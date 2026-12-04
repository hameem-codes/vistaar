"""Tests for Phase 6 PDF/Excel/Audit exports, Cached Demo Mode, and reliability checks."""

import json
from pathlib import Path
import unicodedata

from fastapi.testclient import TestClient
import openpyxl
import pymupdf

from backend.config import Settings
from backend.main import create_app
from tests.test_workbench import _seed_workbench_fixture


def test_pdf_excel_and_audit_exports(tmp_path: Path) -> None:
    _seed_workbench_fixture(tmp_path)
    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path, demo_mode=True)

    with TestClient(create_app(settings)) as client:
        # Record an officer review so decisions & audit history appear in exports
        client.post(
            "/api/v1/workbench/findings/BQ001_boq_1/review",
            json={"action": "accept", "reviewer": "officer_1", "reason": "Verified in sheet"},
        )

        # 1. PDF Export
        pdf_resp = client.post("/api/v1/reports/pdf")
        assert pdf_resp.status_code == 200
        pdf_meta = pdf_resp.json()
        pdf_path = Path(pdf_meta["file_path"])
        assert pdf_path.exists() and pdf_meta["file_size_bytes"] > 0
        assert pdf_meta["demo_mode_active"] is True

        doc = pymupdf.open(pdf_path)
        full_pdf_text = unicodedata.normalize("NFKC", "\n".join(page.get_text("text") for page in doc))
        doc.close()
        assert "CACHED DEMO MODE ACTIVE" in full_pdf_text
        assert "Confirmed Findings (1)" in full_pdf_text
        assert "Unverified Findings (Not Confirmed Defects" in full_pdf_text
        assert "BQ001_boq_1" in full_pdf_text
        assert "officer_1" in full_pdf_text

        # 2. Excel 7-sheet Export
        xlsx_resp = client.post("/api/v1/reports/excel")
        assert xlsx_resp.status_code == 200
        xlsx_path = Path(xlsx_resp.json()["file_path"])
        assert xlsx_path.exists()

        wb = openpyxl.load_workbook(xlsx_path, data_only=True)
        assert wb.sheetnames == [
            "Executive Summary",
            "All Findings",
            "Confirmed Findings",
            "Unverified Findings",
            "Skipped Checks",
            "Rule Summary",
            "Officer Decisions",
            "Audit History",
            "Extraction Summary",
            "Formula Error Groups",
            "Formula Error Review Evidence",
            "Formula Error Review History",
        ]
        assert wb["All Findings"].max_row == 3  # header + 2 findings
        assert wb["Confirmed Findings"].max_row == 2
        assert wb["Unverified Findings"].max_row == 2
        assert wb["Skipped Checks"].max_row == 2
        assert wb["Audit History"].max_row == 2
        wb.close()

        # 3. Audit Export (read-only)
        aud_resp = client.post("/api/v1/reports/audit")
        assert aud_resp.status_code == 200
        aud_path = Path(aud_resp.json()["file_path"])
        aud_pkg = json.loads(aud_path.read_text(encoding="utf-8"))
        assert aud_pkg["validation_run_id"] == "val_test"
        assert len(aud_pkg["audit_history"]) == 1
        assert aud_pkg["dashboard_summary"]["accepted_findings"] == 1


def test_demo_status_reset_and_reliability_guards(tmp_path: Path) -> None:
    _seed_workbench_fixture(tmp_path)
    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path, demo_mode=True)

    with TestClient(create_app(settings)) as client:
        status_before = client.get("/api/v1/demo/status").json()
        assert status_before["demo_mode"] is True
        assert status_before["cached_outputs_available"] is True
        assert status_before["validation_run_id"] == "val_test"
        assert status_before["restored_findings_count"] == 2
        assert status_before["pending_review_count"] == 2

        client.post(
            "/api/v1/workbench/findings/BQ001_boq_1/review",
            json={"action": "reject", "reviewer": "demo_user", "reason": "Test reset"},
        )
        assert client.get("/api/v1/demo/status").json()["reviewed_count"] == 1

        # Reset demo reviews safely
        reset_resp = client.post("/api/v1/demo/reset")
        assert reset_resp.status_code == 200
        assert reset_resp.json()["findings_reset_count"] == 2
        assert reset_resp.json()["audit_entries_cleared"] == 1
        assert reset_resp.json()["source_datasets_untouched"] is True

        status_after = client.get("/api/v1/demo/status").json()
        assert status_after["pending_review_count"] == 2
        assert status_after["reviewed_count"] == 0

        # Mismatched expected_run_id -> 409 Conflict (no silent mixing)
        mismatch = client.post("/api/v1/reports/pdf", params={"expected_run_id": "val_other_run"})
        assert mismatch.status_code == 409


def test_missing_or_corrupted_processed_outputs(tmp_path: Path) -> None:
    # Missing files
    empty_dir = tmp_path / "empty_proc"
    client_empty = TestClient(create_app(Settings(_env_file=None, datasets_dir=empty_dir, processed_data_dir=empty_dir)))
    assert client_empty.post("/api/v1/reports/pdf").status_code == 404
    assert client_empty.get("/api/v1/demo/status").json()["cached_outputs_available"] is False

    # Corrupted validation_report.json
    corrupt_dir = tmp_path / "corrupt_proc"
    (corrupt_dir / "validation").mkdir(parents=True)
    (corrupt_dir / "validation" / "validation_report.json").write_text("{corrupt json", encoding="utf-8")
    client_corrupt = TestClient(create_app(Settings(_env_file=None, datasets_dir=corrupt_dir, processed_data_dir=corrupt_dir)))
    assert client_corrupt.post("/api/v1/reports/excel").status_code == 409
    assert len(client_corrupt.get("/api/v1/demo/status").json()["warnings"]) >= 1


def test_report_download_and_project_isolation(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient
    from backend.config import Settings
    from backend.main import create_app

    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))

    client.post("/api/v1/projects", json={"project_id": "proj-a", "project_name": "Alpha", "dpr_identifier": "A-1"})
    client.post("/api/v1/projects", json={"project_id": "proj-b", "project_name": "Beta", "dpr_identifier": "B-1"})

    # Generate audit JSON in proj-a
    gen_a = client.post("/api/v1/reports/audit?project_id=proj-a")
    assert gen_a.status_code == 200
    fname_a = Path(gen_a.json()["file_path"]).name

    # Download succeeds for proj-a with application/json
    dl_a = client.get(f"/api/v1/reports/download/{fname_a}?project_id=proj-a")
    assert dl_a.status_code == 200
    assert "application/json" in dl_a.headers["content-type"]
    assert f'filename="{fname_a}"' in dl_a.headers["content-disposition"]

    # Project isolation: proj-b cannot download proj-a's file
    dl_b = client.get(f"/api/v1/reports/download/{fname_a}?project_id=proj-b")
    assert dl_b.status_code == 404

    # Missing file & path traversal / invalid extension
    assert client.get("/api/v1/reports/download/missing.pdf?project_id=proj-a").status_code == 404
    assert client.get("/api/v1/reports/download/..%2Fsecret.json?project_id=proj-a").status_code in (400, 404)
    assert client.get("/api/v1/reports/download/bad.txt?project_id=proj-a").status_code == 400


def test_complete_evidence_backed_reporting_cross_format(tmp_path: Path) -> None:
    import json
    import openpyxl
    from fastapi.testclient import TestClient
    from backend.config import Settings
    from backend.main import create_app

    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))
    client.post("/api/v1/projects", json={"project_id": "proj-rep", "project_name": "Rep", "dpr_identifier": "R-1"})

    proj_dir = tmp_path / "projects" / "proj-rep"
    (proj_dir / "audits").mkdir(parents=True, exist_ok=True)
    (proj_dir / "inventory.json").write_text(json.dumps({"total_files": 3, "total_size_mb": 1.5, "counts_by_format": {"xlsx": 3}}), encoding="utf-8")
    (proj_dir / "extraction_summary.json").write_text(json.dumps({"total_records": 42, "extraction_errors": 2}), encoding="utf-8")
    (proj_dir / "audits" / "formula_error_groups.json").write_text(
        json.dumps([{"group_id": "grp-r1", "group_type": "shared_formula_error", "member_count": 2, "workbooks": ["B.xlsx"], "worksheets": ["S1"], "error_types": ["#REF!"], "member_cells": [], "dependency_edges": []}]),
        encoding="utf-8",
    )
    client.post("/api/v1/formula-errors/groups/grp-r1/reviews?project_id=proj-rep", json={"decision": "confirmed_issue", "notes": "Verified in QA"})

    from types import SimpleNamespace
    from backend.validation.models import Severity, ValidationFinding, VerificationStatus
    from backend.workbench import WorkbenchStore
    WorkbenchStore(proj_dir).sync_validation_report(
        SimpleNamespace(
            rule_summaries=[],
            findings=[
                ValidationFinding(
                    finding_id="fnd-rep-1",
                    rule_id="RULE-1",
                    rule_version="1.0",
                    severity=Severity.HIGH,
                    verification_status=VerificationStatus.CONFIRMED,
                    extracted_value="10",
                    explanation="Test",
                    suggested_officer_action="Check",
                )
            ],
        )
    )

    # JSON audit export
    aud = client.post("/api/v1/reports/audit?project_id=proj-rep")
    assert aud.status_code == 200
    aud_json = json.loads(Path(aud.json()["file_path"]).read_text(encoding="utf-8"))
    assert aud_json["inventory_summary"]["total_files"] == 3
    assert aud_json["extraction_summary"]["total_records"] == 42
    assert len(aud_json["formula_error_groups"]) == 1
    assert aud_json["formula_error_groups"][0]["review_decision"] == "confirmed_issue"
    assert aud_json["formula_error_groups"][0]["evidence_snapshot"]["group_id"] == "grp-r1"
    assert aud_json["formula_error_groups"][0]["evidence_changed"] is False
    assert len(aud_json["formula_error_review_history"]) == 1

    # Excel export
    xls = client.post("/api/v1/reports/excel?project_id=proj-rep")
    assert xls.status_code == 200
    wb = openpyxl.load_workbook(xls.json()["file_path"])
    assert "Extraction Summary" in wb.sheetnames
    assert "Formula Error Groups" in wb.sheetnames
    assert "Formula Error Review Evidence" in wb.sheetnames
    assert "Formula Error Review History" in wb.sheetnames
    assert wb["Formula Error Groups"].cell(2, 1).value == "grp-r1"
    assert wb["Formula Error Groups"].cell(2, 6).value == "confirmed_issue"
    assert wb["Formula Error Review Evidence"].cell(2, 1).value == "grp-r1"
    assert wb["Formula Error Review History"].cell(2, 3).value == "grp-r1"


def test_reporting_resilience_missing_and_malformed_artifacts(tmp_path: Path) -> None:
    import json
    from fastapi.testclient import TestClient
    from backend.config import Settings
    from backend.main import create_app

    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))
    client.post("/api/v1/projects", json={"project_id": "proj-res", "project_name": "Res", "dpr_identifier": "RES-1"})

    proj_dir = tmp_path / "projects" / "proj-res"
    feg_file = proj_dir / "audits" / "formula_error_groups.json"
    feg_file.parent.mkdir(parents=True, exist_ok=True)
    feg_file.write_text(
        json.dumps([{"group_id": "grp-res-1", "group_type": "shared_formula_error", "member_count": 1, "workbooks": ["R.xlsx"], "worksheets": ["S1"], "error_types": ["#REF!"], "member_cells": [], "dependency_edges": []}]),
        encoding="utf-8",
    )
    client.post("/api/v1/formula-errors/groups/grp-res-1/reviews?project_id=proj-res", json={"decision": "deferred", "notes": "Preserved"})

    # 1. Missing formula_error_groups.json -> historical review & snapshot preserved, evidence_changed None
    feg_file.unlink()
    aud1 = client.post("/api/v1/reports/audit?project_id=proj-res")
    assert aud1.status_code == 200
    data1 = json.loads(Path(aud1.json()["file_path"]).read_text(encoding="utf-8"))
    assert len(data1["formula_error_groups"]) == 1
    assert data1["formula_error_groups"][0]["review_decision"] == "deferred"
    assert data1["formula_error_groups"][0]["evidence_changed"] is None
    assert data1["formula_error_groups"][0]["evidence_snapshot"]["group_id"] == "grp-res-1"

    # 2. Malformed formula_error_groups.json -> no crash, historical review preserved
    feg_file.write_text("{bad json", encoding="utf-8")
    aud2 = client.post("/api/v1/reports/audit?project_id=proj-res")
    assert aud2.status_code == 200
    data2 = json.loads(Path(aud2.json()["file_path"]).read_text(encoding="utf-8"))
    assert len(data2["formula_error_groups"]) == 1
    assert data2["formula_error_groups"][0]["evidence_changed"] is None


def test_export_run_id_integrity_and_missing_run_rejection(tmp_path: Path) -> None:
    import json
    from fastapi.testclient import TestClient
    from backend.config import Settings
    from backend.main import create_app
    from backend.validation.models import ValidationRunReport

    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))
    client.post("/api/v1/projects", json={"project_id": "proj-run", "project_name": "RunTest", "dpr_identifier": "RUN-1"})
    proj_dir = tmp_path / "projects" / "proj-run"

    # 1. Missing validation run & findings -> 404 on PDF and Excel
    for ep in ("/api/v1/reports/pdf", "/api/v1/reports/excel"):
        resp = client.post(f"{ep}?project_id=proj-run")
        assert resp.status_code == 404

    # 2. Missing validation_report.json with explicit expected_run_id -> 409 (never silent no_run)
    for ep in ("/api/v1/reports/pdf", "/api/v1/reports/excel", "/api/v1/reports/audit"):
        resp = client.post(f"{ep}?project_id=proj-run&expected_run_id=val_missing_123")
        assert resp.status_code == 409

    # 3. Create cached validation_report.json -> all three exports use exact same run_id
    from datetime import datetime, timezone
    val_dir = proj_dir / "validation"
    val_dir.mkdir(parents=True, exist_ok=True)
    run = ValidationRunReport(
        run_id="val_20261204T120000Z_abc12345",
        executed_at_utc=datetime.now(timezone.utc),
        processed_data_dir=str(proj_dir),
        total_rules=10,
        executed_rules=10,
        skipped_rules=0,
        total_findings=0,
        confirmed_findings=0,
        unverified_findings=0,
        evidence_coverage_pct=100.0,
    )
    (val_dir / "validation_report.json").write_text(run.model_dump_json(indent=2), encoding="utf-8")

    pdf_resp = client.post("/api/v1/reports/pdf?project_id=proj-run&expected_run_id=val_20261204T120000Z_abc12345")
    xls_resp = client.post("/api/v1/reports/excel?project_id=proj-run&expected_run_id=val_20261204T120000Z_abc12345")
    aud_resp = client.post("/api/v1/reports/audit?project_id=proj-run&expected_run_id=val_20261204T120000Z_abc12345")
    assert pdf_resp.status_code == 200
    assert xls_resp.status_code == 200
    assert aud_resp.status_code == 200
    assert pdf_resp.json()["validation_run_id"] == "val_20261204T120000Z_abc12345"
    assert xls_resp.json()["validation_run_id"] == "val_20261204T120000Z_abc12345"
    assert aud_resp.json()["validation_run_id"] == "val_20261204T120000Z_abc12345"
    aud_json = json.loads(Path(aud_resp.json()["file_path"]).read_text(encoding="utf-8"))
    assert aud_json["validation_run_id"] == "val_20261204T120000Z_abc12345"

    # 4. Unknown/mismatched expected_run_id -> 409 on all three
    for ep in ("/api/v1/reports/pdf", "/api/v1/reports/excel", "/api/v1/reports/audit"):
        resp = client.post(f"{ep}?project_id=proj-run&expected_run_id=val_wrong_999")
        assert resp.status_code == 409
