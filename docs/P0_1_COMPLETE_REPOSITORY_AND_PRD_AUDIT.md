# VISTAAR — P0.1: Complete Repository & PRD Audit

**Audit Date:** 2026-12-04  
**Role:** Senior Backend Architect & Independent Code Auditor  
**Scope:** Audit-only baseline of the Vistaar repository before implementation begins. No application code, validation rules, frontend behavior, or dependencies were modified.

---

## 1. Executive Summary

- **Repository Health:** The backend test suite (`pytest -q`) passes **116 tests, 1 skipped** (in 51.63 s), and the frontend TypeScript check (`npx tsc --noEmit`) passes with **0 errors**.
- **Authoritative PRD / Review Documents:** Neither the authoritative **PRD v3 (1 December 2026)** nor **`Review.pdf` (4 December 2026)** is present in the repository. Requirement traceability below is therefore audited against the codebase, tests, and existing `VISTAAR_REQUIREMENT_TRACEABILITY_UPDATED.csv` (with any unverified PRD v3-specific deltas flagged).
- **Previously Reported Validation & Matching Fixes:** Direct code inspection confirms that:
  - `CH001` and `CH002` enforce `_CHAINAGE_TOLERANCE_M = 1` (findings only beyond 1 m).
  - `XD002` enforces `tol_m = max(10.0, align.design_length_m * 0.005)`.
  - `XD001` includes `parse_compound_span_total_m` for compound-span total-length comparison (`>= 0.05` m).
  - `backend/matching/matcher.py` (`_dims_compatible`) uses `parse_compound_span_total_m`.
- **Live Data / Snapshot Discrepancy:** While `processed_data/manifest.json` lists 15 documents, `processed_data/latest_summary.json` currently reflects a single-file run (`total_documents_targeted: 1`, `total_records_extracted: 155940`), and `processed_data/validation/validation_report.json` reflects a 1-finding run (`val_20261203T152827Z_71e4f803`, `findings: 1`, `rules: 0`). Previously reported full-dataset figures (15 targeted / 9 processed / 6 skipped / 183,124 records / 69 findings) are not currently materialized in `latest_summary.json` or `validation_report.json`.
- **Uncommitted Changes:** 9 files have uncommitted local modifications in the working tree (preserved untouched).

---

## 2. Repository Baseline

| Item | Observed Value |
|---|---|
| **Branch** | `main...origin/main [ahead 1]` |
| **Commit Hash** | `015bfc16ddc2c2d2105e75e322d953dcd13fa3ac` |
| **Python Version** | `Python 3.12.14` (via `.venv\Scripts\python.exe`; system `python` not on PATH) |
| **Backend Dependencies** | `fastapi>=0.115.0,<1.0.0`, `openpyxl>=3.1.5,<4.0.0`, `pydantic>=2.9.0,<3.0.0`, `pydantic-settings>=2.5.0,<3.0.0`, `pymupdf>=1.24.0,<2.0.0`, `python-pptx>=1.0.2,<2.0.0`, `uvicorn[standard]>=0.30.0,<1.0.0`; dev: `httpx`, `pytest` |
| **Frontend Stack** | React `^18.3.1`, TypeScript `^5.6.3`, Vite `^6.0.3`, Tailwind CSS `^4.0.0`, `lucide-react` |
| **Backend Modules** | `ai`, `api`, `extraction`, `inventory`, `matching`, `normalization`, `provenance`, `reporting`, `validation`, `workbench` |
| **Frontend Pages** | `DocumentsPage.tsx`, `ExtractionPage.tsx`, `FindingsPage.tsx`, `OverviewPage.tsx`, `ProjectsPage.tsx`, `ReportsPage.tsx`, `ReviewWorkbenchPage.tsx`, `SettingsPage.tsx`, `ValidationPage.tsx` |
| **Datasets** | `Datasets/` (5 NH-753B subfolders: PATSC, Plan & Profile, Reports, Technical Schedules, Typical Cross Sections) |
| **Processed Fixtures** | `processed_data/` (`audits/`, `documents/`, `exports/`, `normalized/`, `runs/`, `validation/`, `latest_summary.json`, `manifest.json`, `vistaar_workbench.db`) |
| **Uncommitted Changes (9 files)** | `backend/api/routes/inventory.py`, `backend/matching/matcher.py`, `backend/reporting/snapshot.py`, `backend/validation/rules/chainage_rules.py`, `backend/validation/rules/cross_doc_rules.py`, `tests/test_inventory.py`, `tests/test_reporting_and_demo.py`, `tests/test_validation_rules.py`, `tests/test_xd001_matching_regression.py` |

---

## 3. F1–F18 Requirement Traceability Matrix

> **Note:** PRD v3 (1 Dec 2026) and `Review.pdf` (4 Dec 2026) are missing from the repository. Acceptance criteria below are cross-checked against `VISTAAR_REQUIREMENT_TRACEABILITY_UPDATED.csv`, codebase, and tests.

| ID | Requirement | Status | Source File / Symbol | Test File / Evidence | Remaining Gap | Owner |
|---|---|---|---|---|---|---|
| **F1** | PDF/Excel DPR ingestion & page indexing | **DONE** | `backend/inventory/`, `backend/extraction/pdf_extractor.py`, `excel_extractor.py` | `tests/test_inventory.py`, `tests/test_extractors.py` | None observed | Dev 1 |
| **F1a** | Day-1 extraction spike report | **DONE** | `docs/EXTRACTION_AND_NORMALIZATION.md`, `docs/` | Spike artifacts in `docs/` | None | Dev 1 |
| **F2** | Extract chainages, structures, dimensions, quantities with provenance & confidence | **DONE** | `backend/extraction/`, `backend/extraction/ocr.py` | `tests/test_extraction_pipeline.py`, `tests/test_ocr_foundation.py` | OCR tested with mocks | Dev 1 |
| **F3** | Chainage/unit normalization & cross-doc entity matching | **DONE** | `backend/normalization/`, `backend/matching/matcher.py` | `tests/test_normalization.py`, `tests/test_matching.py`, `tests/test_xd001_matching_regression.py` | None observed | Dev 1 |
| **F4** | Chainage gap, overlap & project-limits checks (CH001–CH003) | **DONE** | `backend/validation/rules/chainage_rules.py` | `tests/test_validation_rules.py` | None observed | Dev 1 |
| **F5** | Schedule vs report/drawing cross-doc consistency (XD001–XD002) | **DONE** | `backend/validation/rules/cross_doc_rules.py` | `tests/test_xd001_matching_regression.py`, `tests/test_validation_rules.py` | None observed | Dev 1 |
| **F6** | BOQ arithmetic, duplicate & quantity-vs-schedule checks (BQ001–BQ003) | **PARTIAL** | `backend/validation/rules/boq_rules.py` | `tests/test_bq001_regression.py`, `tests/test_bq002_regression.py` | `BQ003` skips when no unambiguous `km` total-length BOQ items exist | Dev 1 |
| **F7** | Evidence-linked observation generation | **DONE** | `backend/ai/service.py`, `backend/api/routes/ai.py` | `tests/test_ai_foundation.py` | Tested with synthetic fixtures | Shared |
| **F8** | Officer Review Workbench & evidence viewer | **DONE** | `backend/workbench/`, `backend/api/routes/formula_errors.py`, `ReviewWorkbenchPage.tsx` | `tests/test_workbench.py`, `tests/test_formula_error_reviews.py` | Frontend still uses `Mock*` adapter types | Shared |
| **F9** | Low-confidence extraction & ambiguous-match manual verification; rerun affected rules | **DONE** | `backend/workbench/`, `backend/api/routes/workbench.py` | `tests/test_workbench.py` | None observed | Shared |
| **F10** | Rules-as-data with clause citations, tolerances & versioning | **DONE** | `backend/validation/rules/*.py` (`RuleMetadata`) | `tests/test_validation_rules.py` | `IRC001` clause marked `"Not independently verified"` | Dev 1 |
| **F11** | One selected IRC/MoRTH compliance check (IRC001) | **DONE** | `backend/validation/rules/irc_rules.py` (`Irc001UnderpassHorizontalClearanceRule`) | `tests/test_irc001_regression.py` | Thresholds provisional (DPR-cited, not verified against IRC PDF) | Dev 1 |
| **F12** | Missing-information / completeness checks (CP001) | **DONE** | `backend/validation/rules/completeness_rules.py` | `tests/test_validation_rules.py` | None observed | Dev 1 |
| **F13** | Drawing/GAD extraction | **DEFERRED** | `backend/extraction/pdf_extractor.py` | `tests/test_extractors.py` | CAD drawing categories intentionally skipped | Dev 1 |
| **F14** | LLM-drafted observation text | **PARTIAL** | `backend/ai/provider.py`, `backend/ai/service.py` | `tests/test_ai_foundation.py` | Disabled without `GEMINI_API_KEY` (kept disabled per policy) | Dev 1 |
| **F15** | Exportable review report with audit trail (PDF/Excel/JSON) | **DONE** | `backend/reporting/`, `backend/api/routes/reporting.py` | `tests/test_reporting_and_demo.py` | `ReportsPage.tsx` Excel/JSON triggers & download streaming incomplete | Shared |
| **F16** | Cached demo mode | **DONE** | `backend/reporting/demo.py`, `scripts/bootstrap.py` | `tests/test_reporting_and_demo.py`, `tests/test_bootstrap.py` | None observed | Shared |
| **F17** | Officer/Expert role switch & reviewer identity | **PARTIAL** | `frontend/src/pages/SettingsPage.tsx`, `backend/workbench/` | `tests/test_formula_error_reviews.py` | Reviewer optional; no backend auth/RBAC | Shared |
| **F18** | Skipped-facts counter & grouped repeated findings | **DONE** | `backend/reporting/`, `backend/api/routes/formula_errors.py` | `tests/test_formula_error_api.py`, `tests/test_formula_error_grouper.py` | None observed | Shared |

**Summary Counts:** DONE: **14** | PARTIAL: **3** (F6, F14, F17) | MISSING: **0** | UNVERIFIED: **0** | DEFERRED: **1** (F13)

---

## 4. Backend Correctness Findings

- **A. Extraction & Provenance:** Native PDF/Excel extraction and mocked OCR preserve page/cell references, raw/normalized values, extraction method, and confidence.
- **B. Normalization & Matching:** `backend/matching/matcher.py` (`_dims_compatible`) now parses compound-span expressions (`4X35+8X30m`) via `parse_compound_span_total_m` and compares total length within `0.05` m.
- **C. Validation Engine (Verified):**
  - `CH001` & `CH002`: `_CHAINAGE_TOLERANCE_M = 1`; findings emitted only when `gap_m > 1` or `overlap_m > 1`.
  - `CH003`: Checks `DESIGN` vs `DESIGN` and `EXISTING` vs `EXISTING` project limits; unparseable/ambiguous chainages emit `UNVERIFIED`.
  - `XD001`: Uses `parse_compound_span_total_m` when both sides parse; otherwise falls back to `span_count` / `span_length_m` (`>= 0.05` m). Ambiguous matches with `"conflict"` emit `UNVERIFIED`.
  - `XD002`: Uses `tol_m = max(10.0, align.design_length_m * 0.005)`.
  - `BQ001`: `abs(expected - item.amount) > max(1.0, 0.005 * abs(expected))`, filtering header/column-index rows.
  - `BQ002`: Intra-document, intra-sheet/section duplicate detection.
  - `BQ003`: Skips when no unambiguous `km` total-length BOQ items exist.
  - `CP001`: Checks expected DPR categories, extraction errors (`UNVERIFIED`), and single-source TCS segments (`CONFIRMED`).
  - `IRC001`: Provisional thresholds (`VUP >= 20.0`, `LVUP >= 12.0`, `SVUP >= 7.0`), all findings marked `UNVERIFIED` with `"Not independently verified"` clause metadata.
- **D. Workbench & Reporting:** `backend/reporting/snapshot.py` now raises `SnapshotError` if `expected_run_id` is provided when `validation_report.json` is missing or has a mismatched `run_id`.
- **E. Security & Reliability:**
  - `backend/api/routes/inventory.py` (`_safe_resolve_file`) now uses `Path.is_relative_to(base_dir)` and catches `(OSError, RuntimeError, ValueError)`, fixing prefix-bypass edge cases.
  - `GEMINI_API_KEY` is only referenced in `backend/ai/provider.py` and remains disabled by default; no external DPR transmission occurs.

---

## 5. Frontend & API Integration Findings

- TypeScript compilation (`npx tsc --noEmit`) passes cleanly.
- Per `docs/FRONTEND_INTEGRATION_AUDIT.md`:
  - `ProjectsPage.tsx` uses static `projectsDemoData.ts` with no backend `project_id` scoping.
  - `ReportsPage.tsx` wires `POST /api/v1/reports/pdf` but lacks Excel/JSON export triggers and persistent backend report history.
  - `FindingsPage.tsx` and `ReviewWorkbenchPage.tsx` still import `Mock*` adapter types from `../data/findingsMockData` and `../data/reviewMockData`.

---

## 6. Data & Evaluation Credibility

- `benchmarks/latest_benchmark_results.json` provides a reproducible **seeded ground-truth benchmark** (`100.0%` evidence coverage, `5.6 ms` elapsed).
- `processed_data/manifest.json` contains **15** entries, but `processed_data/latest_summary.json` currently reflects a **1-document** run (`155,940` records) and `processed_data/validation/validation_report.json` reflects a **1-finding** run (`rules: 0`).
- Therefore, previously reported full-dataset counts (9 processed, 6 skipped, 183,124 records, 418 structures, 1,160 BOQ items, 126 TCS segments, 1,373 formula-error cells) are **not currently materialized** in the active `latest_summary.json` / `validation_report.json` state and would require a full pipeline re-run to reproduce.

---

## 7. Test Execution Results

- **Command:** `.venv\Scripts\pytest.exe -q`
- **Result:** **116 passed, 1 skipped, 2 warnings in 51.63s**
- **Frontend Typecheck:** `npx tsc --noEmit` in `frontend/` — **0 errors** (exit code 0).

---

## 8. Security & Reliability Findings

- Path containment in `backend/api/routes/inventory.py` is hardened via `target.is_relative_to(base_dir)`.
- External LLM calls (`GEMINI_API_KEY`) are disabled by default.

---

## 9. Confirmed Defects (Ranked by Severity)

| ID | Priority | Component | Exact File / Function | Evidence | Expected | Actual | Recommended Correction | Dependencies | Verification |
|---|---|---|---|---|---|---|---|---|---|
| **DEF-01** | **P1** | Docs / Governance | Workspace root | `Get-ChildItem -Recurse` found no PRD v3 or `Review.pdf` | Authoritative PRD v3 & `Review.pdf` available for audit | Both files missing | Add PRD v3 and `Review.pdf` to `docs/` | None | File presence check |
| **DEF-02** | **P1** | Data / Pipeline | `processed_data/latest_summary.json`, `validation_report.json` | `latest_summary.json` has 1 doc; `validation_report.json` has 1 finding | Full-dataset NH-753B summary & validation report | Overwritten by partial/single-file run | Re-run full extraction, normalization, and validation pipeline | None | Inspect JSON counts |
| **DEF-03** | **P2** | Frontend / Reports | `frontend/src/pages/ReportsPage.tsx` | `docs/FRONTEND_INTEGRATION_AUDIT.md` | PDF, Excel, JSON export triggers & file download | Only PDF trigger wired; session-local history | Wire Excel/JSON endpoints & download streaming | Backend reporting routes | Browser QA |
| **DEF-04** | **P2** | Frontend / Projects | `frontend/src/pages/ProjectsPage.tsx` | Imports `projectsDemoData.ts` | Backend-backed multi-project list & `project_id` scoping | Static demo data | Implement project registry API & wire `ProjectsPage.tsx` | Backend project API | `pytest` + Browser QA |
| **DEF-05** | **P2** | Validation / BOQ | `backend/validation/rules/boq_rules.py` (`Bq003BoqVsScheduleQuantityRule`) | `BQ003` skips when no `km` total-length BOQ items exist | Compare BOQ structure/length quantities against schedules | Skipped on NH-753B | Expand unambiguous structure-count / length mapping if needed | None | `pytest` |
| **DEF-06** | **P3** | Frontend / Types | `FindingsPage.tsx`, `ReviewWorkbenchPage.tsx` | Imports `Mock*` types | Pure API-typed components | Uses `Mock*` adapter types | Replace `Mock*` types with API types | None | `npx tsc --noEmit` |

---

## 10. Unverified Claims Requiring Investigation

1. **PRD v3 (1 Dec 2026) & `Review.pdf` (4 Dec 2026) deltas:** Cannot be verified until those documents are added to the repository.
2. **Full-dataset NH-753B metrics (183,124 records, 69 findings, 1,373 formula-error cells):** Cannot be verified from current `latest_summary.json` / `validation_report.json` without re-running the full pipeline.

---

## 11. Dependency Map & 12. Recommended Implementation Order (P1–P5)

1. **P1 (Baseline & Governance):** Commit or review the 9 uncommitted files; add PRD v3 and `Review.pdf` to `docs/`; re-run full NH-753B pipeline to regenerate `processed_data/`.
2. **P2 (Reporting & Downloads):** Wire Excel/JSON export triggers and file-download streaming in `ReportsPage.tsx`.
3. **P3 (Multi-Project Isolation):** Add backend `project_id` scoping and wire `ProjectsPage.tsx`.
4. **P4 (Frontend Cleanup):** Remove `Mock*` adapter types from `FindingsPage.tsx` and `ReviewWorkbenchPage.tsx`.
5. **P5 (Validation Depth):** Expand `BQ003` mapping and independently verify `IRC001` clause numbers against IRC:SP:84-2019.

---

## 13. Explicitly Deferred Requirements

- **F13 (Drawing/GAD Extraction):** Explicitly deferred; CAD drawing categories are skipped in `pdf_extractor.py`.
- **F14 (Live LLM Observation Drafting):** Disabled by policy without `GEMINI_API_KEY`; deterministic/mocked mode only.
