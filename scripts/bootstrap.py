"""Fresh-environment bootstrap and dataset manifest verification for Vistaar."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

from backend.api.routes.projects import _projects_db
from backend.config import Settings, get_settings
from backend.workbench import WorkbenchStore


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_dataset_manifest(datasets_dir: Path, output_path: Path) -> dict[str, Any]:
    """Scan datasets_dir, compute SHA-256 hashes, and write dataset_manifest.json."""
    if not datasets_dir.is_dir():
        return {
            "schema_version": "1.0",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "datasets_dir": str(datasets_dir),
            "status": "missing",
            "total_files": 0,
            "files": [],
        }
    files: list[dict[str, Any]] = []
    for p in sorted(datasets_dir.rglob("*")):
        if p.is_file():
            files.append(
                {
                    "relative_path": p.relative_to(datasets_dir).as_posix(),
                    "size_bytes": p.stat().st_size,
                    "sha256": _sha256_file(p),
                }
            )
    manifest = {
        "schema_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "datasets_dir": str(datasets_dir),
        "status": "ready" if files else "empty",
        "total_files": len(files),
        "files": files,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def bootstrap_environment(settings: Settings, *, seed_demo: bool = False) -> dict[str, Any]:
    """Initialize storage directories, SQLite schemas, and dataset manifest."""
    processed = settings.resolved_processed_data_dir
    datasets = settings.resolved_datasets_dir
    for sub in [processed, processed / "exports", processed / "audits", processed / "projects"]:
        sub.mkdir(parents=True, exist_ok=True)

    with _projects_db(settings) as conn:
        if seed_demo:
            now = datetime.now(timezone.utc).isoformat()
            conn.execute(
                """
                INSERT OR IGNORE INTO projects (
                    project_id, project_name, dpr_identifier, description, status, dataset_ref, created_at_utc, updated_at_utc
                ) VALUES (?, ?, ?, ?, 'Active', ?, ?, ?)
                """,
                ("proj-demo", "Demo DPR Corridor (Sample)", "DEMO-001", "Clearly marked demo fixture", "", now, now),
            )
            conn.commit()

    WorkbenchStore(processed)
    manifest = build_dataset_manifest(datasets, processed / "dataset_manifest.json")
    return {
        "python_version": sys.version.split()[0],
        "processed_data_dir": str(processed),
        "datasets_dir": str(datasets),
        "dataset_status": manifest["status"],
        "total_files": manifest["total_files"],
        "demo_seeded": seed_demo,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap Vistaar fresh environment")
    parser.add_argument("--demo-fixture", action="store_true", help="Seed clearly labeled demo project fixture")
    args = parser.parse_args()
    result = bootstrap_environment(get_settings(), seed_demo=args.demo_fixture)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
