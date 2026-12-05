# Phase 3, Task 15A-Fix: Formula Error Evidence Schema & Severity Mapping Audit

**Audit Date:** 2026-12-05  
**Scope:** Strictly read-only nested-schema and severity audit of `processed_data/audits/formula_error_groups.json`.

---

## 1. Nested Schema & Group Types

- **Group Types (`665` total):** `standalone_error` (`249`), `dependency_group` (`236`), `unresolved` (`180`).
- **Evidence Availability:** `root_candidates` (cell reference strings), `member_cells`, `dependency_edges`, `workbooks`, `worksheets`, `error_types`, `evidence_summary`, `confidence_label`, `limitations`.
- **Gap:** The group schema does **not** classify whether an affected cell is a BOQ quantity, rate, cost total, or auxiliary calculation.

---

## 2. Revised Severity Mapping Recommendation

- Because semantic cell impact is not encoded in `formula_error_groups.json`, assigning `Major` solely from workbook name or `#REF!` is **not** defensible.
- **Recommended Conservative Default (`FE001`):** `Advisory` (or `Minor` for `dependency_group` with `member_count > 1` and `Advisory` for `standalone_error`/`unresolved`, **PROVISIONAL** pending engineering review).
- **Confidence Gate:** Native `openpyxl` cell extraction carries `confidence=0.95` (`>= 0.80`); if `confidence` is missing (`None`), `engine.py` routes the finding to `UNVERIFIED`.

---

## 3. Integration & Safety

- **Integration:** `ValidationContext.formula_error_groups` → `Fe001FormulaErrorRule` (`FE001_{group_id}`) → `ValidationEngine` → `GET /api/v1/workbench/findings` + PDF/Excel/JSON exports.
- **Safety Confirmation:** Strictly read-only audit; no code, tests, YAML, or `processed_data/` were modified.
