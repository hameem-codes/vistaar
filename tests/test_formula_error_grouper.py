"""Synthetic unit tests for Task 03A/03B deterministic formula-error grouper (15 scenarios)."""

from scripts.formula_error_grouper import group_formula_errors


def _row(
    fn: str,
    sh: str,
    cell: str,
    cls: str,
    val: str = "#REF!",
    up: str = "",
    formula: str = "=A1",
) -> dict:
    return {
        "file_name": fn,
        "sheet": sh,
        "cell": cell,
        "cached_value": val,
        "formula": formula,
        "upstream_error_cells": up,
        "classification": cls,
        "evidence": "synthetic",
    }


def test_01_simple_root_to_dependent_relationship() -> None:
    res = group_formula_errors([
        _row("b1.xlsx", "S1", "A1", "direct_broken_reference"),
        _row("b1.xlsx", "S1", "A2", "dependency_linked", up="S1!A1"),
    ])
    assert res["summary"]["total_groups"] == 1
    assert res["groups"][0]["root_candidates"] == ["S1!A1"]
    assert res["groups"][0]["member_count"] == 2


def test_02_multiple_dependent_cells() -> None:
    res = group_formula_errors([
        _row("b1.xlsx", "S1", "A1", "direct_broken_reference"),
        _row("b1.xlsx", "S1", "A2", "dependency_linked", up="S1!A1"),
        _row("b1.xlsx", "S1", "A3", "dependency_linked", up="S1!A1"),
    ])
    assert res["summary"]["total_groups"] == 1
    assert res["summary"]["total_dependency_members"] == 2


def test_03_cross_sheet_grouping() -> None:
    res = group_formula_errors([
        _row("b1.xlsx", "S1", "A1", "direct_broken_reference"),
        _row("b1.xlsx", "S2", "B1", "dependency_linked", up="S1!A1"),
    ])
    assert res["summary"]["total_groups"] == 1
    assert len(res["groups"][0]["worksheets"]) == 2


def test_04_multiple_root_candidates() -> None:
    res = group_formula_errors([
        _row("b1.xlsx", "S1", "A1", "direct_broken_reference"),
        _row("b1.xlsx", "S1", "A2", "direct_broken_reference"),
        _row("b1.xlsx", "S1", "A3", "dependency_linked", up="S1!A1;S1!A2"),
    ])
    assert res["summary"]["total_groups"] == 1
    assert res["groups"][0]["root_candidates"] == ["S1!A1", "S1!A2"]


def test_05_independent_standalone_errors() -> None:
    res = group_formula_errors([
        _row("b1.xlsx", "S1", "C1", "independent_evaluation_error", val="#DIV/0!"),
    ])
    assert res["summary"]["total_standalone_errors"] == 1
    assert res["groups"][0]["group_type"] == "standalone_error"


def test_06_unresolved_records() -> None:
    res = group_formula_errors([
        _row("b1.xlsx", "S1", "D1", "unresolved"),
    ])
    assert res["summary"]["total_unresolved_records"] == 1
    assert res["groups"][0]["group_type"] == "unresolved"


def test_07_circular_dependencies() -> None:
    res = group_formula_errors([
        _row("b1.xlsx", "S1", "E1", "dependency_linked", up="S1!E2"),
        _row("b1.xlsx", "S1", "E2", "dependency_linked", up="S1!E1"),
    ])
    assert res["summary"]["total_cyclic_groups"] == 1
    assert res["groups"][0]["group_type"] == "cyclic_group"


def test_08_duplicate_edges_deduplicated() -> None:
    res = group_formula_errors([
        _row("b1.xlsx", "S1", "A1", "direct_broken_reference"),
        _row("b1.xlsx", "S1", "A2", "dependency_linked", up="S1!A1;S1!A1"),
    ])
    assert len(res["groups"][0]["dependency_edges"]) == 1


def test_09_duplicate_input_records_removed() -> None:
    res = group_formula_errors([
        _row("b1.xlsx", "S1", "A1", "direct_broken_reference"),
        _row("b1.xlsx", "S1", "A1", "direct_broken_reference"),
    ])
    assert res["summary"]["duplicates_removed"] == 1
    assert res["summary"]["unique_records_grouped"] == 1


def test_10_identical_cell_coordinates_different_workbooks() -> None:
    res = group_formula_errors([
        _row("b1.xlsx", "S1", "A1", "direct_broken_reference"),
        _row("b2.xlsx", "S1", "A1", "direct_broken_reference"),
    ])
    assert res["summary"]["total_groups"] == 2


def test_11_deterministic_group_ids() -> None:
    rows = [
        _row("b1.xlsx", "S1", "A1", "direct_broken_reference"),
        _row("b1.xlsx", "S1", "A2", "dependency_linked", up="S1!A1"),
    ]
    r1 = group_formula_errors(rows)
    r2 = group_formula_errors(list(reversed(rows)))
    assert r1["groups"][0]["group_id"] == r2["groups"][0]["group_id"]


def test_12_empty_input() -> None:
    res = group_formula_errors([])
    assert res["summary"]["total_groups"] == 0
    assert res["groups"] == []


def test_13_missing_dependency_information() -> None:
    res = group_formula_errors([
        _row("b1.xlsx", "S1", "A2", "dependency_linked", up=""),
    ])
    assert res["summary"]["total_groups"] == 1
    assert res["groups"][0]["root_candidates"] == ["S1!A2"]


def test_14_shared_upstream_candidate_multiple_branches() -> None:
    res = group_formula_errors([
        _row("b1.xlsx", "S1", "A1", "direct_broken_reference"),
        _row("b1.xlsx", "S1", "B1", "dependency_linked", up="S1!A1"),
        _row("b1.xlsx", "S2", "C1", "dependency_linked", up="S1!A1"),
    ])
    assert res["summary"]["total_groups"] == 1
    assert res["groups"][0]["member_count"] == 3


def test_15_no_merging_across_workbook_boundaries() -> None:
    res = group_formula_errors([
        _row("b1.xlsx", "S1", "A1", "direct_broken_reference"),
        _row("b2.xlsx", "S1", "A2", "dependency_linked", up="S1!A1"),
    ])
    assert res["summary"]["total_groups"] == 2
