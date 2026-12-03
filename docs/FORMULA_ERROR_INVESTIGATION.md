# NH-753B Formula Error Investigation & Grouping Design (Task 02A)

## 1. Actual Dataset Inventory & Verified Statistics
Inspected directly from local processed `.jsonl` records in `Settings().resolved_processed_data_dir`:
- **Total `formula_error` records**: `1,373`
- **Unique `(file_name, reference)` cells**: `1,373` (`0` duplicate records, `0` records missing workbook/sheet/cell metadata)
- **Affected Workbooks**: `2`
  - `Cost Estimate - Road works (R4) (15.09.2026).xlsx`: `1,321` records across `36` worksheets
  - `Curve Reports NH-753B.xlsx`: `52` records across `2` worksheets (`REF1`: `29`, `e%`: `23`)
- **Error Types (`value`)**:
  - `#REF!`: `930`
  - `#N/A`: `404`
  - `#DIV/0!`: `38`
  - `#VALUE!`: `1`
- **Direct vs. Cascading**:
  - **Direct formula errors** (formula string itself contains `#REF!`, `#N/A`, `#DIV/0!`, `#VALUE!`, `#NAME?`): `404`
  - **Cascading / dependent formula errors**: `969`

## 2. Top Affected Worksheets
- `MEAS. OF FURNITURE`: `264`
- `Mes-SR(Wid)`: `145`
- `Summ-Junction`: `140`
- `Ch. Retaining wall`: `137`
- `CD Works`: `132`
- `Normative`: `84`
- `Crash Barrier Qty`: `44`
- `ABS. OF FURNITURE`: `42`
- `Fill Volume Quantity`: `39`
- `MES Light`: `38`
- `Curve Reports NH-753B.xlsx` (`REF1`: `29`, `e%`: `23`)

## 3. Five Representative Root-to-Cascade Examples
1. `Cost Estimate - Road works (R4) (15.09.2026).xlsx` `[Normative!C14]` (`#REF!`, `=+'TCS Schedule'!C65+'TCS Schedule'!#REF!`) -> `Normative!F14` (`=+E14*C14*10^7`)
2. `Cost Estimate - Road works (R4) (15.09.2026).xlsx` `[Normative!C16]` (`#REF!`, `=+'TCS Schedule'!#REF!+'TCS Schedule'!C64+'TCS Schedule'!#REF!+'TCS Schedule'!#REF!`) -> `Normative!F16` (`=+E16*C16*10^7`)
3. `Cost Estimate - Road works (R4) (15.09.2026).xlsx` `[Normative!C20]` (`#REF!`, `=+('Abs-MCW(Wid)'!#REF!+...)*2/1000`) -> `Normative!F20` (`=+E20*C20*10^7`)
4. `Cost Estimate - Road works (R4) (15.09.2026).xlsx` `[Normative!H20]` (`#REF!`, `=+#REF!`) -> `Normative!I20` (`=+G20-H20`)
5. `Cost Estimate - Road works (R4) (15.09.2026).xlsx` `[Normative!C25]` (`#REF!`, `=+#REF!`) -> `Normative!F25` (`=+E25*C25*10^7`)

## 4. Data-Quality & Extraction Limitations
- **Traceable**: Every `formula_error` record retains `file_name`, `sheet`, `cell`, cached `value`, and `formula` string, enabling deterministic intra-sheet (`E14`, `SUM(G14:G16)`) and cross-sheet (`'TCS Schedule'!C65`) dependency edge parsing.
- **Limitations**:
  - Formulas that evaluate to `#DIV/0!` (divisor is `0`/blank) or `#N/A` (e.g., `VLOOKUP` miss) reference non-error cells, so their upstream trigger cell is not in the `formula_error` set; these must be classified as **Independent** or **Unresolved** rather than forced into an upstream `#REF!` group.
  - External workbook links or indirect/array formulas without explicit cell coordinates cannot be traced from `formula_error` records alone.

## 5. Proposed Deterministic Grouping Strategy
1. **Normalize cell coordinates**: Strip `$` anchors (`$E$8` -> `E8`) and resolve sheet prefixes (`'Sheet Name'!A1` or default to current sheet).
2. **Classify nodes**:
   - **Direct Root Error**: Formula string contains literal `#REF!`, `#N/A`, `#DIV/0!`, `#VALUE!`, `#NAME?`.
   - **Independent Error**: Formula evaluates to `#DIV/0!` / `#N/A` / `#VALUE!` with no upstream `formula_error` dependencies (e.g., division by zero or lookup miss).
   - **Cascading Error**: Formula references one or more upstream `formula_error` cells (directly or via range expansion `A1:A10`).
   - **Unresolved Error**: Formula cannot be parsed or references an unresolvable external/dynamic range.
3. **Graph traversal**: Build a directed dependency graph `(workbook, sheet, cell) -> upstream (workbook, sheet, cell)` and compute connected root-to-cascade groups. Shared upstream roots list all affected downstream cells; multi-root cascades record all contributing roots without double-counting.
4. **Distinguish technical vs. financial impact**: Label findings as spreadsheet formula-integrity issues unless linked to a normalized `BoqItem` or cost summary cell.

## 6. Proposed Data Model & Module Structure
- **Module**: `backend/validation/formula_grouping.py` (with `FormulaErrorGroup`, `FormulaErrorGroupingReport`, `FormulaDependencyEdge`).
- **Metrics**: `total_records`, `unique_root_errors`, `cascading_linked`, `independent_errors`, `unresolved_errors`, `duplicates_removed`, `affected_workbooks`, `affected_sheets`, `boq_linked_count`, `cost_summary_linked_count` (reconciling to `1,373`).

## 7. API / Reporting Changes & Phased Plan
- **Phase 1**: Implement `backend/validation/formula_grouping.py` + unit tests (`test_formula_grouping.py`) covering direct, cascading, shared-root, independent `#DIV/0!`/`#N/A`, duplicate, and unresolved cases.
- **Phase 2**: Expose `GET /api/v1/extraction/formula-groups` and surface grouped root errors in `ExtractionPage` and PDF/Excel/Audit reports.
