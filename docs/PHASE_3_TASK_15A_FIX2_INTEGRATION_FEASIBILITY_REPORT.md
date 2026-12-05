# Phase 3, Task 15A-Fix2: Formula Error Integration Feasibility Verification

**Audit Date:** 2026-12-05  
**Decision:** **FEASIBLE WITH CONSERVATIVE `Advisory` DEFAULT**  
**Scope:** Strictly read-only verification of `processed_data/audits/formula_error_groups.json` and integration points.

---

## 1. Representative Nested Schema (`formula_error_groups.json`)

- **`dependency_group` (`grp_7eac55c6d6`):** `root_candidates`: `list[str]` (`['MEAS. OF FURNITURE!A1']`), `member_cells`: `list[dict]` (`member_count: 8`), `dependency_edges`: `list[dict]`, `confidence_label`: `'structural_dependency_only'`.
- **`standalone_error` (`std_1dc85adfa3`):** `root_candidates`: `[]`, `member_cells`: `list[dict]` (`member_count: 1`), `dependency_edges`: `[]`, `confidence_label`: `'static_classification_only'`.
- **`unresolved` (`unr_556d26d113`):** `root_candidates`: `[]`, `member_cells`: `list[dict]` (`member_count: 1`), `dependency_edges`: `[]`, `confidence_label`: `'static_classification_only'`.

---

## 2. End-to-End Confidence & Export Feasibility

- **Confidence:** `formula_error_groups.json` stores `confidence_label` (descriptive string), **not** a numeric `confidence` float. Under Task 13B's `min_input_confidence: 0.80` gate, findings without numeric confidence route to `UNVERIFIED` unless numeric extraction confidence (`0.95` from `openpyxl`) is attached.
- **Integration Path:** `ValidationContext` (`backend/validation/base.py`) → `Fe001FormulaErrorRule` (`FE001_{group_id}`, `Advisory` default) → `ValidationEngine` (`backend/validation/registry.py`) → `GET /api/v1/workbench/findings` + PDF/Excel/JSON exports (all 3 exports iterate `ValidationRunReport.findings` automatically).
- **Safety Confirmation:** Strictly read-only; no code, tests, YAML, or `processed_data/` were modified.
