"""Tests for Task 07A fresh-environment bootstrap and dataset manifest."""

import hashlib
import json
from pathlib import Path

from backend.config import Settings
from scripts.bootstrap import bootstrap_environment


def test_bootstrap_missing_datasets_and_demo_fixture(tmp_path: Path) -> None:
    ds_dir = tmp_path / "missing_datasets"
    proc_dir = tmp_path / "processed"
    settings = Settings(_env_file=None, datasets_dir=ds_dir, processed_data_dir=proc_dir)

    res = bootstrap_environment(settings, seed_demo=True)
    assert res["dataset_status"] == "missing"
    assert res["total_files"] == 0
    assert res["demo_seeded"] is True
    assert (proc_dir / "vistaar_projects.db").is_file()
    assert (proc_dir / "vistaar_workbench.db").is_file()


def test_bootstrap_manifest_and_sha256(tmp_path: Path) -> None:
    ds_dir = tmp_path / "datasets"
    ds_dir.mkdir()
    sample = ds_dir / "sample.xlsx"
    sample.write_bytes(b"vistaar-sample-bytes")
    expected_hash = hashlib.sha256(b"vistaar-sample-bytes").hexdigest()

    proc_dir = tmp_path / "processed"
    settings = Settings(_env_file=None, datasets_dir=ds_dir, processed_data_dir=proc_dir)
    res = bootstrap_environment(settings, seed_demo=False)
    assert res["dataset_status"] == "ready"
    assert res["total_files"] == 1

    manifest = json.loads((proc_dir / "dataset_manifest.json").read_text(encoding="utf-8"))
    assert manifest["total_files"] == 1
    assert manifest["files"][0]["relative_path"] == "sample.xlsx"
    assert manifest["files"][0]["sha256"] == expected_hash
