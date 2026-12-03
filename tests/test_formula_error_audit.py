"""Synthetic unit tests for Task 02B/02C formula-error classification script."""

from scripts.audit_formula_error_dependencies import classify_formula_errors


def _rec(fn: str, sheet: str, cell: str, val: str, formula: str) -> dict:
    return {
        "file_name": fn,
        "content_type": "formula_error",
        "source_locator": {"sheet": sheet, "cell": cell},
        "content": {"value": val, "formula": formula},
    }


def test_classify_formula_errors_synthetic_cases() -> None:
    records = [
        _rec("b1.xlsx", "S1", "A1", "#REF!", "=+'Other'!#REF!"),
        _rec("b1.xlsx", "S1", "A2", "#REF!", "=+A1*2"),
        _rec("b1.xlsx", "S1", "A3", "#DIV/0!", "=+B1/B2"),
        _rec("b1.xlsx", "S1", "A4", "#N/A", "=VLOOKUP(C1,D1:E10,2,FALSE)"),
        _rec("b1.xlsx", "S1", "A5", "#REF!", ""),
        _rec("b1.xlsx", "S1", "A6", "#REF!", "=[External.xlsx]Sheet1!A1"),
        _rec("b1.xlsx", "S1", "A1", "#REF!", "=+'Other'!#REF!"),  # duplicate
        _rec("b2.xlsx", "S1", "A2", "#VALUE!", "=+A1*2"),  # cross-workbook boundary
        _rec("b1.xlsx", "S1", "A7", "#REF!", "=SUM(A1:A3)"),  # range expansion
        _rec("b1.xlsx", "S1", "A8", "#REF!", "=IFERROR(A1, 0)"),  # guarded -> dependency_linked
        _rec("b1.xlsx", "S1", "A9", "#REF!", "=SUM(Z1:Z2000)"),  # excessively large range
        _rec("b1.xlsx", "S1", "A10", "#DIV/0!", '=IF(B1=0, "A1", B1/B2)'),  # string literal "A1" ignored
        _rec("b1.xlsx", "S1", "A11", "#REF!", "='S1'!$A$1*2"),  # absolute + quoted sheet
    ]
    res = classify_formula_errors(records)
    assert res["total_records"] == 13
    assert res["unique_cells"] == 12
    assert res["duplicates"] == 1
    by_cell = {(d["file_name"], d["cell"]): d["classification"] for d in res["details"]}
    assert by_cell[("b1.xlsx", "A1")] == "direct_broken_reference"
    assert by_cell[("b1.xlsx", "A2")] == "dependency_linked"
    assert by_cell[("b1.xlsx", "A3")] == "independent_evaluation_error"
    assert by_cell[("b1.xlsx", "A4")] == "independent_evaluation_error"
    assert by_cell[("b1.xlsx", "A5")] == "unresolved"
    assert by_cell[("b1.xlsx", "A6")] == "unresolved"
    assert by_cell[("b2.xlsx", "A2")] == "independent_evaluation_error"
    assert by_cell[("b1.xlsx", "A7")] == "dependency_linked"
    assert by_cell[("b1.xlsx", "A8")] == "dependency_linked"
    assert by_cell[("b1.xlsx", "A9")] == "unresolved"
    assert by_cell[("b1.xlsx", "A10")] == "independent_evaluation_error"
    assert by_cell[("b1.xlsx", "A11")] == "dependency_linked"
    assert res["by_classification"].get("confirmed_cascading", 0) == 0
