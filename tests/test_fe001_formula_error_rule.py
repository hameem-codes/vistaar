"""Tests for FE001 formula error root-cause group validation rule (Task 15B)."""

import json
from pathlib import Path

from backend.validation.base import ValidationContext
from backend.validation.engine import run_validation_engine
from backend.validation.models import Severity, VerificationStatus


def test_fe001_emits_one_advisory_unverified_finding_per_unique_group(tmp_path: Path) -> None:
    groups = [
        {
            "group_id": "grp_1",
            "group_type": "dependency_group",
            "root_candidates": ["MEAS!A1"],
            "member_count": 8,
            "workbooks": ["Cost.xlsx"],
            "worksheets": ["MEAS"],
            "error_types": ["#REF!"],
            "confidence_label": "structural_dependency_only",
            "limitations": [],
        },
        {
            "group_id": "grp_1",  # duplicate group_id must be suppressed
            "group_type": "dependency_group",
            "root_candidates": ["MEAS!A1"],
            "member_count": 8,
            "workbooks": ["Cost.xlsx"],
        },
        {
            "group_id": "std_2",
            "group_type": "standalone_error",
            "root_candidates": [],
            "member_count": 1,
            "workbooks": ["Curve.xlsx"],
            "worksheets": ["Sheet1"],
            "error_types": ["#N/A"],
            "confidence_label": "static_classification_only",
        },
    ]
    rep = run_validation_engine(
        tmp_path,
        context=ValidationContext(formula_error_groups=groups),
        enabled_rule_ids=["FE001"],
        persist=False,
    )
    assert rep.total_findings == 2
    assert {f.finding_id for f in rep.findings} == {"FE001_grp_1", "FE001_std_2"}
    for f in rep.findings:
        assert f.severity == Severity.ADVISORY
        assert f.verification_status == VerificationStatus.UNVERIFIED
        assert f.confidence is None


def test_fe001_loads_from_audits_json_and_exports(tmp_path: Path) -> None:
    audits = tmp_path / "audits"
    audits.mkdir(parents=True)
    (audits / "formula_error_groups.json").write_text(
        json.dumps([{"group_id": "unr_9", "group_type": "unresolved", "member_count": 2, "workbooks": ["Cost.xlsx"]}]),
        encoding="utf-8",
    )
    rep = run_validation_engine(tmp_path, enabled_rule_ids=["FE001"], persist=False)
    assert rep.total_findings == 1
    assert rep.findings[0].finding_id == "FE001_unr_9"
