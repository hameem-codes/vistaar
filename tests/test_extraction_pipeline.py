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
