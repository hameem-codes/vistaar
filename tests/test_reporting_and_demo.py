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
