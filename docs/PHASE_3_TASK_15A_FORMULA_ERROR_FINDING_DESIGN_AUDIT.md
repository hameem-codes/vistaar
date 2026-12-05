# Phase 3, Task 15A: Formula Error Finding Contract & Severity Mapping Audit

**Audit Date:** 2026-12-05  
**Scope:** Strictly read-only design audit of `processed_data/audits/formula_error_groups.json` (`665` groups) and `FE001` integration.

---

## 1. Actual Group Schema (`formula_error_groups.json`)

- **Keys:** `group_id`, `group_type`, `root_candidates`, `member_cells`, `member_count`, `dependency_edges`, `workbooks`, `worksheets`, `error_types`, `evidence_summary`, `confidence_label`, `limitations`.
- **Mapping to 1 Finding:** Emit **1 `ValidationFinding` per `group_id`** (`finding_id = f"FE001_{group_id}"`), retaining `workbooks`, `worksheets`, `root_candidates`, `member_count`, and `error_types` in `extracted_value`.

---

## 2. Provisional Severity Classification (Requires Engineering Approval)

| Category | Evidence | Proposed Severity | Status |
|---|---|---|---|
| Cost Estimate / BOQ totals or quantities | Workbook/sheet is Cost Estimate or BOQ (`Cost Estimate - Road works...`) | `Major` | **PROVISIONAL** |
| Engineering design / curve reports | `Curve Reports NH-753B.xlsx` | `Major` | **PROVISIONAL** |
| Unresolved / unknown impact (`group_type == "unresolved"`) | Root cause or downstream impact unknown | `Advisory` / `UNVERIFIED` | **PROVISIONAL** |

---

## 3. Recommended `FE001` Rule Contract & Integration Path

- **Rule ID:** `FE001` (`1.0.0`), `default_severity: Major` (provisional), `min_input_confidence: 0.80`, `clause: None` (internal workbook integrity check).
- **Integration Path:** Load `audits/formula_error_groups.json` into `ValidationContext.formula_error_groups` → register `Fe001FormulaErrorRule` in `backend/validation/registry.py` → `ValidationEngine` emits `ValidationFinding`s → automatically serialized by `GET /api/v1/workbench/findings` and PDF/Excel/JSON exports.
- **Safety Confirmation:** Strictly read-only audit; no code, tests, YAML, or `processed_data/` were modified.
