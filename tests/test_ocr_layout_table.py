"""Tests for Task 09D-5 OCR Bounding-Box Provenance & Table Reconstruction."""

from backend.extraction.ocr import OCRLineBox, reconstruct_table_rows


def test_reconstruct_table_rows_preserves_row_and_column_order() -> None:
    lines = [
        OCRLineBox(text="12+400", bbox=[150, 50, 220, 70], confidence=0.98),
        OCRLineBox(text="Box Culvert", bbox=[20, 52, 120, 72], confidence=0.95),
        OCRLineBox(text="Structure", bbox=[20, 10, 110, 30], confidence=0.99),
        OCRLineBox(text="Chainage", bbox=[150, 12, 230, 32], confidence=0.99),
    ]
    rows = reconstruct_table_rows(lines)
    assert rows == [
        ["Structure", "Chainage"],
        ["Box Culvert", "12+400"],
    ]


def test_reconstruct_table_grid_preserves_empty_cells_and_flags_ambiguity() -> None:
    from backend.extraction.ocr import reconstruct_table_grid

    # Row 1 has 3 columns; Row 2 has an empty middle cell
    lines = [
        OCRLineBox(text="Item", bbox=[20, 10, 60, 30]),
        OCRLineBox(text="Unit", bbox=[150, 10, 190, 30]),
        OCRLineBox(text="Qty", bbox=[280, 10, 310, 30]),
        OCRLineBox(text="PCC M15", bbox=[22, 50, 90, 70]),
        OCRLineBox(text="120", bbox=[282, 50, 315, 70]),
    ]
    res = reconstruct_table_grid(lines)
    assert res["is_ambiguous"] is False
    assert res["rows"] == [
        ["Item", "Unit", "Qty"],
        ["PCC M15", None, "120"],
    ]


def test_ten_fixture_engineering_table_evaluation_matrix() -> None:
    from backend.extraction.ocr import reconstruct_table_grid

    fixtures = [
        # 1. Regular engineering schedule
        [OCRLineBox("ID", [10, 10, 40, 25]), OCRLineBox("Type", [120, 10, 160, 25]), OCRLineBox("S1", [10, 40, 35, 55]), OCRLineBox("VUP", [120, 40, 155, 55])],
        # 2. Unequal column widths
        [OCRLineBox("No", [10, 10, 30, 25]), OCRLineBox("Description of Work", [60, 10, 260, 25]), OCRLineBox("Qty", [350, 10, 380, 25]), OCRLineBox("1", [10, 40, 20, 55]), OCRLineBox("Earthwork", [60, 40, 140, 55]), OCRLineBox("500", [350, 40, 380, 55])],
        # 3. Wrapped structure description (collides in col 1 -> flagged ambiguous)
        [OCRLineBox("B1", [10, 10, 30, 25]), OCRLineBox("Major Bridge", [100, 10, 200, 25]), OCRLineBox("over River", [102, 18, 190, 30])],
        # 4. Empty middle cells
        [OCRLineBox("Item", [10, 10, 40, 25]), OCRLineBox("Unit", [120, 10, 150, 25]), OCRLineBox("Qty", [240, 10, 270, 25]), OCRLineBox("PCC", [10, 40, 40, 55]), OCRLineBox("10", [240, 40, 260, 55])],
        # 5. Merged header row
        [OCRLineBox("Schedule B Summary", [10, 10, 250, 25]), OCRLineBox("ID", [10, 40, 30, 55]), OCRLineBox("Ch", [150, 40, 180, 55])],
        # 6. Two separate tables on one page
        [OCRLineBox("T1", [10, 10, 30, 25]), OCRLineBox("100", [120, 10, 150, 25]), OCRLineBox("T2", [10, 200, 30, 215]), OCRLineBox("200", [120, 200, 150, 215])],
        # 7. Skewed table alignment (within y_tolerance=12)
        [OCRLineBox("A", [10, 10, 25, 25]), OCRLineBox("B", [120, 16, 135, 31])],
        # 8. Multi-page schedule continuation
        [OCRLineBox("S2", [10, 10, 30, 25]), OCRLineBox("LVUP", [120, 10, 160, 25])],
        # 9. BOQ table with quantities and units
        [OCRLineBox("PCC M15", [10, 10, 70, 25]), OCRLineBox("cum", [150, 10, 180, 25]), OCRLineBox("120.5", [260, 10, 300, 25])],
        # 10. OCR-corrupted chainage value
        [OCRLineBox("Culvert", [10, 10, 70, 25]), OCRLineBox("12+4OO", [150, 10, 210, 25])],
    ]

    results = [reconstruct_table_grid(f) for f in fixtures]
    assert all(len(r["rows"]) >= 1 for r in results)
    # Fixture 3 (wrapped within y_tolerance) flags is_ambiguous=True
    assert results[2]["is_ambiguous"] is True
    # Fixture 4 preserves None in middle cell
    assert results[3]["rows"][1][1] is None
    # Fixture 10 preserves exact OCR-corrupted text without altering it
    assert results[9]["rows"][0][1] == "12+4OO"
