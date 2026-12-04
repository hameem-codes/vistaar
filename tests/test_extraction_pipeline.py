"""Integration tests for the extraction pipeline, idempotency, and API routes."""

import json
from pathlib import Path
import zipfile

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.extraction import run_extraction_pipeline
from backend.main import create_app


def _seed_sample_dataset(ds_dir: Path) -> None:
    ds_dir.mkdir(parents=True, exist_ok=True)
    kmz_path = ds_dir / "NH-753B Alignment.kmz"
    with zipfile.ZipFile(kmz_path, "w") as zf:
        zf.writestr(
            "align.kml",
            '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
            "<Placemark><name>116+670</name><Point><coordinates>73.8,21.5</coordinates></Point></Placemark>"
            "</Document></kml>",
        )


def test_pipeline_avoids_duplicate_processing_unless_forced(tmp_path: Path) -> None:
    ds_dir = tmp_path / "Datasets"
    proc_dir = tmp_path / "processed_data"
    _seed_sample_dataset(ds_dir)

    run1 = run_extraction_pipeline(ds_dir, proc_dir)
    assert run1.processed_count == 1
    assert run1.skipped_count == 0
    assert run1.documents[0].skipped_already_processed is False
    jsonl_file = Path(run1.documents[0].output_jsonl_path)
    assert jsonl_file.exists()
    lines = jsonl_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) >= 2
    assert json.loads(lines[0])["file_name"] == "NH-753B Alignment.kmz"

    # Second run with unchanged file should skip
    run2 = run_extraction_pipeline(ds_dir, proc_dir)
    assert run2.processed_count == 0
    assert run2.skipped_count == 1
    assert run2.documents[0].skipped_already_processed is True

    # Forced run should reprocess
    run3 = run_extraction_pipeline(ds_dir, proc_dir, force=True)
    assert run3.processed_count == 1
    assert run3.skipped_count == 0
    assert run3.documents[0].skipped_already_processed is False


def test_extraction_api_endpoints(tmp_path: Path) -> None:
    ds_dir = tmp_path / "Datasets"
    proc_dir = tmp_path / "processed_data"
    _seed_sample_dataset(ds_dir)

    settings = Settings(_env_file=None, datasets_dir=ds_dir, processed_data_dir=proc_dir)
    client = TestClient(create_app(settings))

    post_resp = client.post("/api/v1/extraction/run", json={})
    assert post_resp.status_code == 200
    assert post_resp.json()["processed_count"] == 1

    status_resp = client.get("/api/v1/extraction/status")
    assert status_resp.status_code == 200
    items = status_resp.json()
    assert len(items) == 1
    assert items[0]["file_name"] == "NH-753B Alignment.kmz"


def test_content_fingerprint_detects_same_size_same_mtime_change(tmp_path: Path) -> None:
    import os
    from datetime import datetime, timezone
    from backend.extraction.base import compute_file_fingerprint
    from backend.inventory.models import DatasetFileRecord

    f = tmp_path / "doc.txt"
    f.write_bytes(b"AAAA")
    stat = f.stat()
    rec = DatasetFileRecord(
        file_name="doc.txt",
        relative_path="doc.txt",
        folder_group="root",
        extension=".txt",
        format="other",
        category="unclassified",
        size_bytes=stat.st_size,
        size_mb=0.0,
        modified_at_utc=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
        processing_status="discovered",
    )
    fp1 = compute_file_fingerprint(rec, f)

    # Overwrite with same length and restore exact mtime
    f.write_bytes(b"BBBB")
    os.utime(f, (stat.st_atime, stat.st_mtime))
    fp2 = compute_file_fingerprint(rec, f)
    assert fp1 != fp2


def test_extraction_failure_isolation_and_retry(tmp_path: Path) -> None:
    import openpyxl
    from backend.extraction.pipeline import run_extraction_pipeline
    from backend.inventory import scan_datasets

    ds = tmp_path / "datasets"
    ds.mkdir()
    proc = tmp_path / "processed"

    # 1. Valid Excel file
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Item", "Qty"])
    ws.append(["Culvert", 2])
    wb.save(ds / "valid.xlsx")

    # 2. Malformed PDF file
    bad_pdf = ds / "broken.pdf"
    bad_pdf.write_bytes(b"%PDF-1.4\nnot-a-real-pdf-body")

    summary1 = run_extraction_pipeline(ds, proc)
    assert summary1.processed_count == 1
    assert summary1.failed_count == 1

    # Re-run without fixing: valid.xlsx is skipped (unchanged), broken.pdf is retried
    summary2 = run_extraction_pipeline(ds, proc)
    assert summary2.skipped_count == 1
    assert summary2.failed_count == 1


def test_extraction_corrupted_cache_and_project_isolation(tmp_path: Path) -> None:
    import openpyxl
    from backend.extraction.pipeline import run_extraction_pipeline

    # Project A and Project B with identical relative path "same.xlsx" but different contents
    for label, val in [("a", "AlphaItem"), ("b", "BetaItem")]:
        ds = tmp_path / label / "datasets"
        proc = tmp_path / label / "processed"
        ds.mkdir(parents=True)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["Item", "Qty"])
        ws.append([val, 1])
        wb.save(ds / "same.xlsx")

        s1 = run_extraction_pipeline(ds, proc)
        assert s1.processed_count == 1

        # Remove cached JSONL -> triggers reprocessing cleanly
        out_path = next(proc.rglob("*.jsonl"))
        assert out_path.is_file()
        out_path.unlink()
        s2 = run_extraction_pipeline(ds, proc)
        assert s2.processed_count == 1

    # Verify project isolation: Alpha's JSONL does not contain BetaItem
    alpha_text = next((tmp_path / "a" / "processed").rglob("*.jsonl")).read_text(encoding="utf-8")
    beta_text = next((tmp_path / "b" / "processed").rglob("*.jsonl")).read_text(encoding="utf-8")
    assert "AlphaItem" in alpha_text and "BetaItem" not in alpha_text
    assert "BetaItem" in beta_text and "AlphaItem" not in beta_text
