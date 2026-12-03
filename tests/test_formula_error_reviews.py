"""Tests for Task 04G persistent Formula Error Group review workflow."""

import json
from pathlib import Path
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app


def _seed_group(tmp_path: Path) -> None:
    audits = tmp_path / "audits"
    audits.mkdir(parents=True, exist_ok=True)
    groups = [
        {
            "group_id": "grp_rev1",
            "group_type": "dependency_group",
            "member_count": 1,
            "workbooks": ["BookA.xlsx"],
            "worksheets": ["BookA.xlsx::S1"],
            "error_types": ["#REF!"],
            "confidence_label": "structural_dependency_only",
            "evidence_summary": "1 root",
            "limitations": "Static only",
            "dependency_edges": [],
            "member_cells": [],
        }
    ]
    (audits / "formula_error_groups.json").write_text(json.dumps(groups), encoding="utf-8")


def test_formula_group_review_persistence_and_history(tmp_path: Path) -> None:
    _seed_group(tmp_path)
    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    c1 = TestClient(create_app(settings))

    # Create review
    r = c1.post(
        "/api/v1/formula-errors/groups/grp_rev1/reviews",
        json={"decision": "needs_clarification", "notes": "Check Normative sheet", "reviewer": "Officer A"},
    )
    assert r.status_code == 200
    rev_id = r.json()["review_id"]
    assert r.json()["decision"] == "needs_clarification"

    # Update decision (PATCH)
    u = c1.patch(
        f"/api/v1/formula-errors/reviews/{rev_id}",
        json={"decision": "confirmed_issue", "notes": "Verified broken #REF!"},
    )
    assert u.status_code == 200
    assert u.json()["previous_decision"] == "needs_clarification"
    assert u.json()["decision"] == "confirmed_issue"

    # Simulate backend restart with new create_app(settings)
    c2 = TestClient(create_app(settings))
    hist = c2.get("/api/v1/formula-errors/groups/grp_rev1/reviews").json()
    assert len(hist["reviews"]) == 1
    assert hist["reviews"][0]["decision"] == "confirmed_issue"
    assert len(hist["history"]) == 2

    # Invalid decision / group / review
    assert c2.post("/api/v1/formula-errors/groups/grp_rev1/reviews", json={"decision": "bad"}).status_code == 422
    assert c2.post("/api/v1/formula-errors/groups/missing/reviews", json={"decision": "deferred"}).status_code == 404
    assert c2.patch("/api/v1/formula-errors/reviews/missing", json={"decision": "deferred"}).status_code == 404

    # Review summary & filtering
    rsum = c2.get("/api/v1/formula-errors/reviews/summary").json()
    assert rsum["total_groups"] == 1
    assert rsum["pending_review"] == 0
    assert rsum["reviewed"] == 1
    assert rsum["by_decision"]["confirmed_issue"] == 1
    assert c2.get("/api/v1/formula-errors/groups?review_decision=confirmed_issue").json()["total_matching"] == 1
    assert c2.get("/api/v1/formula-errors/groups?review_status=pending_review").json()["total_matching"] == 0

    # Evidence snapshot captured & immutable across PATCH and restart
    snap = hist["reviews"][0]["evidence_snapshot"]
    assert snap is not None
    assert snap["group_id"] == "grp_rev1"
    assert hist["reviews"][0]["evidence_changed"] is False


def test_evidence_snapshot_comparison_partial_and_unavailable(tmp_path: Path) -> None:
    audits = tmp_path / "audits"
    audits.mkdir(parents=True, exist_ok=True)
    groups = [
        {
            "group_id": "grp-qa-1",
            "group_type": "shared_formula_error",
            "member_count": 12,
            "workbooks": ["wb1.xlsx"],
            "worksheets": ["Sheet1"],
            "error_types": ["#REF!"],
            "member_cells": [
                *[
                    {
                        "role": "root_candidate",
                        "workbook": "wb1.xlsx",
                        "worksheet": "Sheet1",
                        "cell": f"A{i}",
                        "formula": f"=B{i}+1",
                        "cached_value": "#REF!",
                    }
                    for i in range(1, 12)
                ],
                *[
                    {
                        "role": "dependency_member",
                        "workbook": "wb1.xlsx",
                        "worksheet": "Sheet1",
                        "cell": f"C{i}",
                        "formula": f"=A{i}*2",
                        "cached_value": "#REF!",
                    }
                    for i in range(1, 12)
                ],
            ],
            "dependency_edges": [{"from": f"A{i}", "to": f"C{i}"} for i in range(1, 22)],
        }
    ]
    groups_file = audits / "formula_error_groups.json"
    groups_file.write_text(json.dumps(groups), encoding="utf-8")

    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))
    res = client.post(
        "/api/v1/formula-errors/groups/grp-qa-1/reviews",
        json={"decision": "confirmed_issue", "notes": "QA snapshot check"},
    )
    assert res.status_code == 200
    created = res.json()
    snap = created["evidence_snapshot"]
    assert snap["is_partial"] is True
    assert len(snap["root_candidates"]) == 10
    assert len(snap["dependency_members"]) == 10
    assert len(snap["dependency_edges"]) == 20
    assert created["evidence_changed"] is False

    # Mutate formula & cached_value in current artifact -> evidence_changed True
    groups[0]["member_cells"][0]["formula"] = "=B1+999"
    groups[0]["member_cells"][11]["cached_value"] = "#VALUE!"
    groups_file.write_text(json.dumps(groups), encoding="utf-8")

    res_diff = client.get("/api/v1/formula-errors/groups/grp-qa-1/reviews")
    assert res_diff.status_code == 200
    rev_diff = res_diff.json()["reviews"][0]
    assert rev_diff["evidence_changed"] is True
    assert "root_candidates" in rev_diff["evidence_diff_fields"]
    assert "dependency_members" in rev_diff["evidence_diff_fields"]

    # Remove current artifact -> evidence_changed None (indeterminate, not falsely True)
    groups_file.unlink()
    res_unavail = client.get("/api/v1/formula-errors/groups/grp-qa-1/reviews")
    assert res_unavail.status_code == 200
    rev_unavail = res_unavail.json()["reviews"][0]
    assert rev_unavail["evidence_changed"] is None
    assert rev_unavail["evidence_diff_fields"] == []


def test_evidence_snapshot_comparison_all_scenarios(tmp_path: Path) -> None:
    def _make_group():
        return {
            "group_id": "grp-cmp-1",
            "group_type": "shared_formula_error",
            "member_count": 2,
            "workbooks": ["wb1.xlsx"],
            "worksheets": ["Sheet1"],
            "error_types": ["#REF!"],
            "member_cells": [
                {
                    "role": "root_candidate",
                    "workbook": "wb1.xlsx",
                    "worksheet": "Sheet1",
                    "cell": "A1",
                    "formula": "=B1+1",
                    "cached_value": "#REF!",
                },
                {
                    "role": "dependency_member",
                    "workbook": "wb1.xlsx",
                    "worksheet": "Sheet1",
                    "cell": "C1",
                    "formula": "=A1*2",
                    "cached_value": "#REF!",
                },
            ],
            "dependency_edges": [{"from": "A1", "to": "C1"}],
        }

    audits = tmp_path / "audits"
    audits.mkdir(parents=True, exist_ok=True)
    groups = [_make_group()]
    groups_file = audits / "formula_error_groups.json"
    groups_file.write_text(json.dumps(groups), encoding="utf-8")

    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))
    created = client.post(
        "/api/v1/formula-errors/groups/grp-cmp-1/reviews",
        json={"decision": "confirmed_issue", "notes": "Baseline"},
    ).json()
    review_id = created["review_id"]
    original_snap = created["evidence_snapshot"]
    assert original_snap["is_partial"] is False
    assert created["evidence_changed"] is False
    assert created["evidence_diff_fields"] == []

    # 1. No evidence changes
    r_none = client.get("/api/v1/formula-errors/groups/grp-cmp-1/reviews").json()["reviews"][0]
    assert r_none["evidence_changed"] is False
    assert r_none["evidence_diff_fields"] == []

    # 2. Root candidate added
    g = _make_group()
    g["member_cells"].append(
        {
            "role": "root_candidate",
            "workbook": "wb1.xlsx",
            "worksheet": "Sheet1",
            "cell": "A2",
            "formula": "=B2+1",
            "cached_value": "#REF!",
        }
    )
    groups_file.write_text(json.dumps([g]), encoding="utf-8")
    r_root = client.get("/api/v1/formula-errors/groups/grp-cmp-1/reviews").json()["reviews"][0]
    assert r_root["evidence_changed"] is True
    assert r_root["evidence_diff_fields"] == ["root_candidates"]

    # 3. Dependency member removed
    g = _make_group()
    g["member_cells"] = [m for m in g["member_cells"] if m["role"] != "dependency_member"]
    groups_file.write_text(json.dumps([g]), encoding="utf-8")
    r_dep = client.get("/api/v1/formula-errors/groups/grp-cmp-1/reviews").json()["reviews"][0]
    assert r_dep["evidence_changed"] is True
    assert r_dep["evidence_diff_fields"] == ["dependency_members"]

    # 4. Dependency edge added
    g = _make_group()
    g["dependency_edges"].append({"from": "A1", "to": "D1"})
    groups_file.write_text(json.dumps([g]), encoding="utf-8")
    r_edge = client.get("/api/v1/formula-errors/groups/grp-cmp-1/reviews").json()["reviews"][0]
    assert r_edge["evidence_changed"] is True
    assert r_edge["evidence_diff_fields"] == ["dependency_edges"]

    # 5. Group type & metadata changed
    g = _make_group()
    g["group_type"] = "cascade_error"
    g["member_count"] = 99
    g["workbooks"] = ["wb1.xlsx", "wb2.xlsx"]
    g["worksheets"] = ["Sheet1", "Sheet2"]
    g["error_types"] = ["#REF!", "#DIV/0!"]
    groups_file.write_text(json.dumps([g]), encoding="utf-8")
    r_meta = client.get("/api/v1/formula-errors/groups/grp-cmp-1/reviews").json()["reviews"][0]
    assert r_meta["evidence_changed"] is True
    assert set(r_meta["evidence_diff_fields"]) == {
        "group_type",
        "member_count",
        "workbooks",
        "worksheets",
        "error_types",
    }

    # 6. PATCH does not modify original snapshot & history remains intact
    patched = client.patch(
        f"/api/v1/formula-errors/reviews/{review_id}",
        json={"decision": "deferred", "notes": "Updated decision"},
    )
    assert patched.status_code == 200
    after_patch = client.get("/api/v1/formula-errors/groups/grp-cmp-1/reviews").json()
    assert after_patch["reviews"][0]["evidence_snapshot"] == original_snap

    # 7. Restart persistence: new app/client preserves snapshot and history
    client2 = TestClient(create_app(settings))
    after_restart = client2.get("/api/v1/formula-errors/groups/grp-cmp-1/reviews").json()
    assert after_restart["reviews"][0]["evidence_snapshot"] == original_snap
    assert len(after_restart["history"]) == 2
    assert after_restart["history"][0]["new_decision"] == "deferred"
    assert after_restart["history"][1]["new_decision"] == "confirmed_issue"

    # 8. Current artifact unavailable -> indeterminate
    groups_file.unlink()
    r_unavail = client2.get("/api/v1/formula-errors/groups/grp-cmp-1/reviews").json()["reviews"][0]
    assert r_unavail["evidence_changed"] is None
    assert r_unavail["evidence_diff_fields"] == []
