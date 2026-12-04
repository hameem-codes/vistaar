# VISTAAR — P1.0: Authoritative Baseline Reconciliation

**Date:** 2026-12-04  
**Role:** Independent Senior Software Architect  
**Authoritative Sources:**
1. `PRD v3 (Final) DPR Intelligence & Validation Workbench.pdf` (1 December 2026, 18 pages)
2. `Review.pdf` (4 December 2026, 15 pages — historical code-review snapshot)
3. [P0_1_COMPLETE_REPOSITORY_AND_PRD_AUDIT.md](file:///c:/Users/matee/OneDrive/Desktop/Vistaar/docs/P0_1_COMPLETE_REPOSITORY_AND_PRD_AUDIT.md)

**Scope:** Audit and reconciliation only. No application code, validation rules, frontend behavior, or data were modified.

---

## 1. Repository Baseline & Safety

- **Branch:** `main...origin/main [ahead 1]`
- **Commit:** `015bfc16ddc2c2d2105e75e322d953dcd13fa3ac`
- **Working-Tree Status:** All 9 previously reported modified files remain preserved untouched, plus `docs/P0_1_COMPLETE_REPOSITORY_AND_PRD_AUDIT.md` (untracked). No new code changes appeared since P0.1.
- **Test Baseline (from P0.1):** `.venv\Scripts\pytest.exe -q` -> **116 passed, 1 skipped, 2 warnings in 51.63s**; `npx tsc --noEmit` -> **0 errors**.

---

## 2. Authoritative PRD Requirements Matrix (F1–F18 + F1a)

> **Reconciliation Note:** Previous traceability spreadsheets (`VISTAAR_REQUIREMENT_TRACEABILITY_UPDATED.csv`) marked several requirements `Complete` that fall short of PRD v3 wording. Statuses below are strictly reconciled against PRD v3 and actual code.

| ID | Requirement | Corrected Status | Code / Test Evidence | Remaining Gap vs PRD v3 | Owner |
|---|---|---|---|---|---|
| **F1** | PDF/Excel DPR ingestion & page indexing | **DONE** | `backend/inventory/`, `backend/extraction/pdf_extractor.py`, `excel_extractor.py`; `test_inventory.py`, `test_extractors.py` | None | Dev 1 |
| **F1a** | Day-1 extraction spike report | **MISSING** | No Day-1 spike report file exists in `docs/` (`EXTRACTION_AND_NORMALIZATION.md` is general architecture, not an F1a spike report) | Create formal Day-1 spike report documenting per-doc-type reliability & scope cuts | Dev 1 |
| **F2** | Extract chainages, structures, dimensions, quantities with provenance & confidence | **PARTIAL** | `backend/extraction/`, `ocr.py`; `test_extraction_pipeline.py` | `confidence` is `None` for native text; `extraction_method` not consistently propagated; bounding boxes OCR-only | Dev 1 |
| **F3** | Chainage/unit normalization & cross-doc entity matching | **PARTIAL** | `backend/normalization/`, `backend/matching/matcher.py`; `test_normalization.py`, `test_matching.py` | Default window is 25 m (PRD: 50 m); no fuzzy name matching; no numeric match score; pairwise matching rather than N-source graph | Dev 1 |
| **F4** | Chainage gap, overlap & project-limits checks (CH001–CH003) | **PARTIAL** | `backend/validation/rules/chainage_rules.py`; `test_validation_rules.py` | Tolerances/logic match, but `Severity` enum uses `high` instead of `Major` | Dev 1 |
| **F5** | Schedule vs report/drawing cross-doc consistency (XD001–XD002) | **PARTIAL** | `backend/validation/rules/cross_doc_rules.py`; `test_xd001_matching_regression.py` | `XD001` lacks 1% relative tolerance (`max(0.05m, 1%)`) and Critical escalation for primary design parameters | Dev 1 |
| **F6** | BOQ arithmetic, duplicate & quantity-vs-schedule checks (BQ001–BQ003) | **PARTIAL** | `backend/validation/rules/boq_rules.py`; `test_bq001_regression.py`, `test_bq002_regression.py` | `BQ001` uses 0.5% (PRD: 0.1%) & lacks Minor/Major escalation; `BQ002` lacks fuzzy `>0.95` & Advisory tier; `BQ003` skips on NH-753B | Dev 1 |
| **F7** | Evidence-linked observation generation | **PARTIAL** | `backend/ai/service.py`, `backend/validation/models.py` | Findings lack quantified severity rationale referencing rubric line; "requirement relied upon" only on `IRC001` | Shared |
| **F8** | Officer Review Workbench & evidence viewer | **PARTIAL** | `backend/workbench/`, `ReviewWorkbenchPage.tsx`, `ReviewEvidenceViewer.tsx` | No highlighted source PDF page in evidence viewer; no entity-centric side-by-side node view; `Mock*` types remain | Shared |
| **F9** | Low-confidence extraction & ambiguous-match manual verification; rerun affected rules | **PARTIAL** | `backend/workbench/`, `backend/api/routes/workbench.py` | Works for ambiguous matches, but numeric confidence gating (`<0.80`) is not wired end-to-end | Shared |
| **F10** | Rules-as-data with clause citations, tolerances & versioning | **MISSING** | `backend/validation/models.py` (`RuleMetadata` in Python only) | No schema-validated YAML/JSON rule files; rules cannot be edited without changing Python code | Dev 1 |
| **F11** | One selected IRC/MoRTH compliance check (IRC001) | **PARTIAL** | `backend/validation/rules/irc_rules.py`; `test_irc001_regression.py` | Properly marked provisional (`"Not independently verified"`), but `Severity` enum uses `high` instead of `Major` | Dev 1 |
| **F12** | Missing-information / completeness checks (CP001+) | **PARTIAL** | `backend/validation/rules/completeness_rules.py` | `CP001` checks categories/TCS, not scheduled-structure-without-matched-drawing (`Advisory`) | Dev 1 |
| **F13** | Drawing/GAD extraction | **DEFERRED** | `backend/extraction/pdf_extractor.py` | Explicitly deferred (CAD drawing categories skipped) | Dev 1 |
| **F14** | LLM-drafted observation text *(Optional / P2, disabled by policy)* | **PARTIAL** | `backend/ai/provider.py`, `backend/ai/service.py` | Optional P2 feature; disabled without `GEMINI_API_KEY` (kept disabled per local-only policy); no 0.5 disagreement cap | Dev 1 |
| **F15** | Exportable review report with audit trail (PDF/Excel/JSON) | **PARTIAL** | `backend/reporting/`, `ReportsPage.tsx` | Backend supports PDF/Excel/JSON, but `ReportsPage.tsx` only wires PDF trigger & lacks file-download streaming | Shared |
| **F16** | Cached demo mode | **DONE** | `backend/reporting/demo.py`, `scripts/bootstrap.py` | None | Shared |
| **F17** | Officer/Expert role switch & reviewer identity | **PARTIAL** | `SettingsPage.tsx`, `backend/workbench/` | Local UI switch (`Officer`/`Reviewer`, not `Expert`); no Expert rule-edit/approval workflow; reviewer optional | Shared |
| **F18** | Skipped-facts counter & grouped repeated findings | **PARTIAL** | `backend/reporting/`, `backend/api/routes/formula_errors.py` | Formula-error grouping exists, but PRD's `"N facts and M links skipped as unverified or ambiguous"` counter is missing | Shared |

**Corrected Counts:** **DONE: 2** (`F1`, `F16`) | **PARTIAL: 14** (`F2`, `F3`, `F4`, `F5`, `F6`, `F7`, `F8`, `F9`, `F11`, `F12`, `F14` [optional P2], `F15`, `F17`, `F18`) | **MISSING: 2** (`F1a`, `F10`) | **DEFERRED: 1** (`F13`) | **UNVERIFIED: 0**  
*(Total: 2 + 14 + 2 + 1 = 19 items: F1–F18 + F1a).*

---

## 3. Historical `Review.pdf` Defects Revalidated vs Dismissed

| `Review.pdf` Finding | Current Status |
|---|---|
| `CH001` flags any gap > 0 m | **DISMISSED (Fixed in uncommitted diff):** `_CHAINAGE_TOLERANCE_M = 1` now enforced. |
| `CH002` has no 1 m tolerance | **DISMISSED (Fixed in uncommitted diff):** `_CHAINAGE_TOLERANCE_M = 1` now enforced. |
| `XD002` tolerance mismatch | **DISMISSED (Fixed in uncommitted diff):** `tol_m = max(10.0, align.design_length_m * 0.005)` now enforced. |
| Rules are not data (no YAML/JSON) | **REVALIDATED:** Confirmed still Python-only `RuleMetadata`. |
| Per-fact confidence not populated | **REVALIDATED:** Confirmed `confidence` is `None` for native text. |
| `XD001` lacks 1% relative tolerance & Critical escalation | **REVALIDATED:** Confirmed `>= 0.05` m fixed, always `HIGH`. |
| `BQ001` uses 0.5% instead of 0.1% | **REVALIDATED:** Confirmed `0.005` in `boq_rules.py`. |
| No `"Machine-generated, pending officer review"` label | **REVALIDATED:** Not found in UI/backend. |
| No Day-1 spike report (`F1a`) | **REVALIDATED:** No `F1a` spike report in `docs/`. |

---

## 4. Exact Validation-Rule Compliance Matrix

| Rule | PRD v3 Requirement | Current Code (`backend/validation/rules/`) | Compliance |
|---|---|---|---|
| **CH001** | Gap > 1 m; **Major** | `gap_m > 1`; `Severity.HIGH` | Tolerance **MATCHES**; Severity **DIFFERS** (`HIGH` vs `Major`) |
| **CH002** | Overlap > 1 m; **Major** | `overlap_m > 1`; `Severity.HIGH` | Tolerance **MATCHES**; Severity **DIFFERS** |
| **CH003** | Project limits; 0 m; **Major** | `ch_m < low or ch_m > high`; `Severity.HIGH` | Logic **MATCHES**; Severity **DIFFERS** |
| **XD001** | `max(0.05 m, 1%)`; **Major** (**Critical** if primary param) | `>= 0.05` m fixed (compound & simple); always `Severity.HIGH` | **DIFFERS:** Missing `1%` relative term & `Critical` escalation |
| **XD002** | `max(10 m, 0.5%)`; **Critical** | `max(10.0, align.design_length_m * 0.005)`; `Severity.HIGH` | Tolerance **MATCHES**; Severity **DIFFERS** (`HIGH` vs `Critical`) |
| **BQ001** | `max(Rs 1, 0.1%)`; **Minor** (**Major** above escalation) | `max(1.0, 0.005 * abs(expected))`; `Severity.HIGH` | **DIFFERS:** Uses `0.5%` instead of `0.1%`, no `Minor`/`Major` escalation |
| **BQ002** | Exact item code or fuzzy > 0.95; **Major** (code) / **Advisory** (desc+unit+rate) | Exact normalized tuple match; `Severity.MEDIUM` | **DIFFERS:** No fuzzy `>0.95` match, no `Major`/`Advisory` split |
| **BQ003** | `max(1%, unit minimum)`; **Major** | `abs(qty - tcs_km) > 0.05` km; `Severity.MEDIUM` | **DIFFERS:** Fixed `0.05` km, `MEDIUM` severity, skips on NH-753B |
| **CP001** | Missing scheduled structure drawing; **Advisory** | Checks missing DPR categories & single-source TCS; `Severity.MEDIUM` | **DIFFERS:** Scope & severity (`MEDIUM` vs `Advisory`) |
| **IRC001** | **Major** while provisional; **Critical** only after verification gate | `Severity.HIGH`, `VerificationStatus.UNVERIFIED`, `"Provisional / Unverified"` | Gate **MATCHES**; Severity **DIFFERS** (`HIGH` vs `Major`) |

---

## 5. Confidence, Provenance & Entity Matching Audits

- **Confidence & Provenance:** `ValidationFinding` has `confidence` and `confidence_gate_reason`, but native-text/Excel extractors do not populate `0.95` by default, OCR cap (`0.85`) is not enforced end-to-end as a numeric gate (`0.80`), and `extraction_method` is not propagated to all normalized records.
- **Entity Matching (`backend/matching/matcher.py`):**
  - Default `chainage_tolerance_m` is `25` m (PRD specifies `50` m).
  - Deterministic chainage + type + dimension matching works; no fuzzy name matching and no numeric match score on `EntityMatch`.
  - Ambiguous links emit `XD001_ambig_*` (`UNVERIFIED`) rather than being silently suppressed, and chainage disagreements do not emit a standalone chainage-conflict finding.

---

## 6. Nine-File Diff Review

| File | Problem Addressed | PRD Correctness | Test Coverage | Regression Risk | Recommendation |
|---|---|---|---|---|---|
| `backend/api/routes/inventory.py` | Path traversal / prefix bypass in `_safe_resolve_file` | **Correct** (`is_relative_to`) | `tests/test_inventory.py` | Low | **KEEP** |
| `backend/reporting/snapshot.py` | Silent mismatch when `validation_report.json` missing | **Correct** (`SnapshotError`) | `tests/test_reporting_and_demo.py` | Low | **KEEP** |
| `backend/validation/rules/chainage_rules.py` | `CH001`/`CH002` 1 m tolerance | **Matches PRD tolerance** | `tests/test_validation_rules.py` | Low | **KEEP** |
| `backend/validation/rules/cross_doc_rules.py` | `XD001` compound-span parsing & `XD002` `max(10m, 0.5%)` | `XD002` **Matches**; `XD001` partial (needs 1% term) | `tests/test_xd001_matching_regression.py` | Low | **KEEP** (extend `XD001` in P2) |
| `backend/matching/matcher.py` | Compound-span compatibility in `_dims_compatible` | **Matches** | `tests/test_xd001_matching_regression.py` | Low | **KEEP** |
| `tests/test_*.py` (4 files) | Regression tests for above 5 fixes | **Correct** | Self | Low | **KEEP** |

---

## 7. Full-Dataset Pipeline Recovery Assessment

- **Why `latest_summary.json` shows 1 document:** A subsequent single-file extraction run (`run_20261202T130015Z_1dda9ded` on `Cost Estimate - Road works (R4)`) overwrote `processed_data/latest_summary.json`, and a single-finding validation run (`val_20261203T152827Z_71e4f803`) overwrote `processed_data/validation/validation_report.json`.
- **Reproducibility & Safety:** `Datasets/` (15 files) is intact and read-only. Re-running the full pipeline is deterministic, **but will overwrite** `processed_data/latest_summary.json`, `processed_data/validation/validation_report.json`, and `processed_data/vistaar_workbench.db` if run against `processed_data/`.
- **Recommendation:** Back up `processed_data/` (or use a separate `VISTAAR_PROCESSED_DATA_DIR`) before running a controlled full-dataset extraction -> normalization -> matching -> validation sequence.

---

## 8. Confirmed Defects & Recommended Implementation Sequence

1. **P1 (Baseline & Governance):** Keep/commit the 9 uncommitted files; back up `processed_data/` and run controlled full-dataset pipeline; author `F1a` Day-1 spike report in `docs/`.
2. **P2 (Rules-as-Data & Rule Alignment):** Introduce schema-validated YAML/JSON rules (`F10`), align `Severity` enum (`Critical`, `Major`, `Minor`, `Advisory`), and update `XD001` (`1%` + `Critical`), `BQ001` (`0.1%` + escalation), `BQ002` (fuzzy `>0.95` + `Advisory`), `BQ003`, `CP001`.
3. **P3 (Confidence & Matching):** Propagate `0.95` native / `0.85` OCR cap / `0.80` gate threshold (`F2`, `F9`); add `50 m` window, fuzzy name, and numeric match score (`F3`); add `"N facts and M links skipped"` counter (`F18`).
4. **P4 (Reporting & Projects):** Wire Excel/JSON export + download streaming in `ReportsPage.tsx` (`F15`); add `project_id` scoping in `ProjectsPage.tsx`.
5. **P5 (Workbench Polish):** Add `"Machine-generated, pending officer review"` label, Expert rule-approval workflow (`F17`), and highlighted PDF page evidence (`F8`).
