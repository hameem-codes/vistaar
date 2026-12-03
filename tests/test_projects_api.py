"""Tests for persistent Project Registry API (Task 05D)."""

from pathlib import Path
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app


def test_projects_registry_crud_selection_and_restart_persistence(tmp_path: Path) -> None:
    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))

    # Empty initially
    res0 = client.get("/api/v1/projects")
    assert res0.status_code == 200
    assert res0.json() == {"projects": [], "active_project_id": None}

    # Create two projects
    p1 = client.post(
        "/api/v1/projects",
        json={
            "project_id": "proj-nh753b",
            "project_name": "NH-753B 4-Laning",
            "dpr_identifier": "NH-753B",
            "description": "GJ/MH Border - Netrang",
            "dataset_ref": "Datasets/NH-753B",
        },
    )
    assert p1.status_code == 201
    p2 = client.post(
        "/api/v1/projects",
        json={
            "project_id": "proj-qa2",
            "project_name": "QA Corridor 2",
            "dpr_identifier": "QA-002",
        },
    )
    assert p2.status_code == 201

    # Detail & 404
    assert client.get("/api/v1/projects/proj-nh753b").status_code == 200
    assert client.get("/api/v1/projects/missing-id").status_code == 404

    # Update metadata
    upd = client.patch(
        "/api/v1/projects/proj-qa2",
        json={"description": "Updated QA description"},
    )
    assert upd.status_code == 200
    assert upd.json()["description"] == "Updated QA description"

    # Select active project
    sel = client.post("/api/v1/projects/proj-nh753b/select")
    assert sel.status_code == 200
    assert sel.json()["active_project_id"] == "proj-nh753b"

    # Archive second project
    arch = client.post("/api/v1/projects/proj-qa2/archive")
    assert arch.status_code == 200
    assert arch.json()["status"] == "Archived"
    assert client.post("/api/v1/projects/proj-qa2/select").status_code == 409

    # Persistence after restart
    client2 = TestClient(create_app(settings))
    listed = client2.get("/api/v1/projects").json()
    assert listed["active_project_id"] == "proj-nh753b"
    assert len(listed["projects"]) == 2


def test_two_project_workbench_isolation(tmp_path: Path) -> None:
    from types import SimpleNamespace
    from backend.validation.models import Severity, ValidationFinding, VerificationStatus
    from backend.workbench import WorkbenchStore

    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))

    client.post(
        "/api/v1/projects",
        json={"project_id": "proj-a", "project_name": "Project A", "dpr_identifier": "DPR-A"},
    )
    client.post(
        "/api/v1/projects",
        json={"project_id": "proj-b", "project_name": "Project B", "dpr_identifier": "DPR-B"},
    )

    store_a = WorkbenchStore(tmp_path / "projects" / "proj-a")
    store_a.sync_validation_report(
        SimpleNamespace(
            rule_summaries=[],
            findings=[
                ValidationFinding(
                    finding_id="fnd-a-1",
                    rule_id="RULE-A",
                    rule_version="1.0",
                    severity=Severity.HIGH,
                    verification_status=VerificationStatus.CONFIRMED,
                    extracted_value="100",
                    explanation="Finding in Project A",
                    suggested_officer_action="Inspect A",
                )
            ]
        )
    )

    res_a = client.get("/api/v1/workbench/findings?project_id=proj-a")
    assert res_a.status_code == 200
    assert len(res_a.json()["items"]) == 1
    assert res_a.json()["items"][0]["finding"]["finding_id"] == "fnd-a-1"

    res_b = client.get("/api/v1/workbench/findings?project_id=proj-b")
    assert res_b.status_code == 200
    assert len(res_b.json()["items"]) == 0

    assert client.get("/api/v1/workbench/findings?project_id=nonexistent").status_code == 404


def test_full_multi_project_route_isolation(tmp_path: Path) -> None:
    import json

    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))

    client.post(
        "/api/v1/projects",
        json={"project_id": "proj-alpha", "project_name": "Alpha", "dpr_identifier": "ALPHA-1"},
    )
    client.post(
        "/api/v1/projects",
        json={"project_id": "proj-beta", "project_name": "Beta", "dpr_identifier": "BETA-1"},
    )

    # Seed formula-error group only in proj-alpha
    alpha_audits = tmp_path / "projects" / "proj-alpha" / "audits"
    alpha_audits.mkdir(parents=True, exist_ok=True)
    (alpha_audits / "formula_error_groups.json").write_text(
        json.dumps(
            [
                {
                    "group_id": "grp-alpha-1",
                    "group_type": "shared_formula_error",
                    "member_count": 1,
                    "workbooks": ["Alpha.xlsx"],
                    "worksheets": ["Sheet1"],
                    "error_types": ["#REF!"],
                    "member_cells": [],
                    "dependency_edges": [],
                }
            ]
        ),
        encoding="utf-8",
    )

    # Alpha sees grp-alpha-1 and can review it; Beta does not
    r_alpha = client.get("/api/v1/formula-errors/groups?project_id=proj-alpha")
    assert r_alpha.status_code == 200
    assert len(r_alpha.json()["items"]) == 1
    assert r_alpha.json()["items"][0]["group_id"] == "grp-alpha-1"

    rev_alpha = client.post(
        "/api/v1/formula-errors/groups/grp-alpha-1/reviews?project_id=proj-alpha",
        json={"decision": "confirmed_issue", "notes": "Alpha only"},
    )
    assert rev_alpha.status_code == 200

    r_beta = client.get("/api/v1/formula-errors/groups?project_id=proj-beta")
    assert r_beta.status_code == 404  # No formula_error_groups.json in proj-beta

    # Invalid project_id returns 404 across scoped routes
    for path in [
        "/api/v1/inventory?project_id=missing-proj",
        "/api/v1/extraction/summary?project_id=missing-proj",
        "/api/v1/formula-errors/groups?project_id=missing-proj",
        "/api/v1/validation/latest?project_id=missing-proj",
        "/api/v1/workbench/findings?project_id=missing-proj",
    ]:
        assert client.get(path).status_code == 404
