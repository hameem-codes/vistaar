# Phase 3, Task 15: Formula Error First-Class Finding Integration Audit

**Audit Date:** 2026-12-05  
**Scope:** Strictly read-only audit of Excel formula-error detection, grouping, and validation integration.

---

## 1. Existing Architecture & Current Counts

- **Extraction:** `backend/extraction/excel_extractor.py` emits `ContentType.FORMULA_ERROR` records preserving workbook, sheet, cell, formula text, and error value.
- **Grouping & API:** `backend/api/routes/formula_errors.py` serves `processed_data/audits/formula_error_groups.json` and `formula_error_group_summary.json`:
  - `1,373` unique formula-error records → **`665` root-cause groups** (`417` root candidates, `527` dependency members, `249` standalone, `180` unresolved).
  - Workbooks: `Cost Estimate - Road works (R4) (15.09.2026).xlsx` (`1,321`), `Curve Reports NH-753B.xlsx` (`52`).
  - Error types: `#REF!` (`930`), `#N/A` (`404`), `#DIV/0!` (`38`), `#VALUE!` (`1`).
- **Frontend:** `FormulaErrorGroupsPanel.tsx` on `ExtractionPage.tsx`.

---

## 2. End-to-End Data Flow & Gaps

```
ExcelExtractor (FORMULA_ERROR) → processed_data/audits/formula_error_groups.json → /api/v1/formula-errors/* → FormulaErrorGroupsPanel.tsx
                                                                                  [GAP: Does NOT enter ValidationEngine / Findings / Exports]
```

- **Missing:** No `ValidationRule` (e.g., `BQ004` or `FE001`) reads `formula_error_groups` into `ValidationContext` to emit **1 `ValidationFinding` per root-cause group** (avoiding 1,373 duplicate findings).

---

## 3. Recommended Design (Pending Approval)

1. **Dedicated Rule + YAML Config:** Add `FE001` (or `BQ004`) with `default_severity: Major` (or `Minor` for `#N/A` / unresolved, subject to engineering approval) and `min_input_confidence: 0.80`.
2. **One Finding Per Root-Cause Group:** Emit 1 `ValidationFinding` per group (`finding_id = f"FE001_{group_id}"`), preserving workbook, sheet, root cell, formula text, error value, and affected-cell count in `extracted_value`.
3. **Exports:** Automatically included in PDF/Excel/JSON exports once emitted as `ValidationFinding`s.
4. **Safety Confirmation:** Strictly read-only audit; no code, tests, YAML, or `processed_data/` were modified.
