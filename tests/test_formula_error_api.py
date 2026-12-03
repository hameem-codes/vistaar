"""Independent API contract tests for Task 03C/03D Formula Error Group endpoints."""

import json
from pathlib import Path
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app


def _seed_audits(tmp_path: Path) -> None:
    audits = tmp_path / "audits"
    audits.mkdir(parents=True, exist_ok=True)
    summary = {"total_input_records": 3, "total_groups": 2}
    groups = [
        {
            "group_id": "grp_test1",
            "group_type": "dependency_group",
            "member_count": 2,
            "workbooks": ["BookA.xlsx"],
            "worksheets": ["BookA.xlsx::S1", "BookA.xlsx::S2"],
            "error_types": ["#REF!"],
            "confidence_label": "structural_dependency_only",
            "evidence_summary": "1 root candidate(s), 1 dependency member(s), 1 edge(s).",
            "limitations": "Static dependency graph only; runtime Excel propagation not verified.",
            "dependency_edges": [{"from": "S1!A1", "to": "S2!B1"}],
            "member_cells": [
                {
                    "workbook": "BookA.xlsx",
                    "worksheet": "S1",
                    "cell": "A1",
                    "formula": "=#REF!",
                    "cached_value": "#REF!",
                    "original_classification": "direct_broken_reference",
                    "role": "root_candidate",
                },
                {
                    "workbook": "BookA.xlsx",
                    "worksheet": "S2",
                    "cell": "B1",
                    "formula": "=S1!A1",
                    "cached_value": "#REF!",
                    "original_classification": "dependency_linked",
                    "role": "dependency_member",
                },
            ],
        },
        {
            "group_id": "std_test2",
            "group_type": "standalone_error",
            "member_count": 1,
            "workbooks": ["BookB.xlsx"],
            "worksheets": ["BookB.xlsx::S1"],
            "error_types": ["#DIV/0!"],
            "confidence_label": "static_classification_only",
            "evidence_summary": "Division by zero",
            "limitations": "No upstream dependency group established.",
            "dependency_edges": [],
            "member_cells": [
                {
                    "workbook": "BookB.xlsx",
                    "worksheet": "S1",
                    "cell": "C1",
                    "formula": "=1/0",
                    "cached_value": "#DIV/0!",
                    "original_classification": "independent_evaluation_error",
                    "role": "standalone_error",
                }
            ],
        },
    ]
    (audits / "formula_error_group_summary.json").write_text(json.dumps(summary), encoding="utf-8")
    (audits / "formula_error_groups.json").write_text(json.dumps(groups), encoding="utf-8")


def _client(tmp_path: Path) -> TestClient:
    return TestClient(create_app(Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)))


def test_01_summary_endpoint(tmp_path: Path) -> None:
    _seed_audits(tmp_path)
    r = _client(tmp_path).get("/api/v1/formula-errors/summary")
    assert r.status_code == 200
    assert r.json()["total_groups"] == 2


def test_02_group_listing_and_deterministic_order(tmp_path: Path) -> None:
    _seed_audits(tmp_path)
    c = _client(tmp_path)
    r1 = c.get("/api/v1/formula-errors/groups")
    r2 = c.get("/api/v1/formula-errors/groups")
    assert r1.status_code == 200
    assert r1.json() == r2.json()
    assert r1.json()["total_matching"] == 2


def test_03_filters_and_cell_search(tmp_path: Path) -> None:
    _seed_audits(tmp_path)
    c = _client(tmp_path)
    assert c.get("/api/v1/formula-errors/groups?workbook=BookA.xlsx").json()["total_matching"] == 1
    assert c.get("/api/v1/formula-errors/groups?worksheet=S2").json()["total_matching"] == 1
    assert c.get("/api/v1/formula-errors/groups?group_type=standalone_error").json()["total_matching"] == 1
    assert c.get("/api/v1/formula-errors/groups?error_type=%23DIV%2F0!").json()["total_matching"] == 1
    assert c.get("/api/v1/formula-errors/groups?confidence_label=structural_dependency_only").json()["total_matching"] == 1
    assert c.get("/api/v1/formula-errors/groups?cell_search=B1").json()["total_matching"] == 1
    assert c.get("/api/v1/formula-errors/groups?workbook=BookA.xlsx&error_type=%23DIV%2F0!").json()["total_matching"] == 0


def test_04_group_detail_and_runtime_flag_false(tmp_path: Path) -> None:
    _seed_audits(tmp_path)
    r = _client(tmp_path).get("/api/v1/formula-errors/groups/grp_test1")
    assert r.status_code == 200
    det = r.json()
    assert det["summary"]["group_id"] == "grp_test1"
    assert det["root_candidates"][0]["cell"] == "A1"
    assert det["dependency_members"][0]["cell"] == "B1"
    assert det["dependency_edges"][0]["runtime_propagation_verified"] is False


def test_05_member_pagination(tmp_path: Path) -> None:
    _seed_audits(tmp_path)
    c = _client(tmp_path)
    p1 = c.get("/api/v1/formula-errors/groups/grp_test1/members?limit=1&offset=0").json()
    p2 = c.get("/api/v1/formula-errors/groups/grp_test1/members?limit=1&offset=1").json()
    assert p1["total_members"] == 2
    assert p1["items"][0]["cell"] == "A1"
    assert p2["items"][0]["cell"] == "B1"


def test_06_invalid_group_id_and_pagination(tmp_path: Path) -> None:
    _seed_audits(tmp_path)
    c = _client(tmp_path)
    assert c.get("/api/v1/formula-errors/groups/nonexistent").status_code == 404
    assert c.get("/api/v1/formula-errors/groups/nonexistent/members").status_code == 404
    assert c.get("/api/v1/formula-errors/groups?limit=0").status_code == 422
    assert c.get("/api/v1/formula-errors/groups?limit=999").status_code == 422
    assert c.get("/api/v1/formula-errors/groups?offset=-1").status_code == 422


def test_07_missing_and_malformed_artifacts(tmp_path: Path) -> None:
    c = _client(tmp_path)
    assert c.get("/api/v1/formula-errors/summary").status_code == 404
    assert c.get("/api/v1/formula-errors/groups").status_code == 404
    audits = tmp_path / "audits"
    audits.mkdir(parents=True, exist_ok=True)
    (audits / "formula_error_groups.json").write_text("{bad json", encoding="utf-8")
    assert c.get("/api/v1/formula-errors/groups").status_code == 500
