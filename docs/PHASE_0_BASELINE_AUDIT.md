# Phase 0 Baseline Audit — Vistaar (NHAI DPR Intelligence & Validation Workbench)

**Audit Date:** 2026-12-05  
**Role:** Principal Software Architect & Independent Code Auditor  
**Scope:** Audit-only baseline of repository, test suite, safety, report/code contradictions, and blockers. No application code or source data was modified.

---

## 1. Repository Baseline

| Item | Observed Value |
|---|---|
| **Repository Path** | `c:\Users\matee\OneDrive\Desktop\Vistaar` |
| **Git Branch** | `main...origin/main` |
| **Current Commit** | `23f2376` (`chore: final repository cleanup & submission hygiene`) |
| **Working-Tree Status** | Clean tracked files; untracked files/directories present (`PRD v3 (Final) DPR Intelligence & Validation Workbench.pdf`, `Review.pdf`, `backups/processed_data_20261204_235500/...`, `processed_data_full_run/`, `processed_data_refreshed/`) |
| **Backend Architecture** | FastAPI (`backend/main.py`, `backend/config.py`), modular packages: `ai/`, `api/routes/`, `extraction/`, `inventory/`, `matching/`, `normalization/`, `provenance/`, `reporting/`, `validation/`, `workbench/` |
| **Frontend Architecture** | React + TypeScript + Vite (`frontend/src/`), pages: `OverviewPage`, `ProjectsPage`, `DocumentsPage`, `ExtractionPage`, `ValidationPage`, `FindingsPage`, `ReviewWorkbenchPage`, `ReportsPage`, `SettingsPage`; components in `components/extraction/`, `components/findings/`, `components/review/` |
| **Validation Rules** | 10 YAML configs in `backend/validation/rule_configs/` (`BQ001`–`BQ003`, `CH001`–`CH003`, `CP001`, `IRC001`, `XD001`–`XD002`) + Python rule classes in `backend/validation/rules/` |
| **Persistence** | SQLite (`vistaar_workbench.db`) via `backend/workbench/store.py` + JSON artifacts in `processed_data/` |

---

## 2. Test Baseline

| Check | Exact Command | Environment | Exit Code | Passed | Failed | Skipped | Warnings | Notes |
|---|---|---|---|---|---|---|---|---|
| **Backend Pytest Suite** | `.\.venv\Scripts\python.exe -m pytest -q` | Windows 11, Python 3.12.14, `.venv` | `0` | `129` | `0` | `1` | `2` | 2 PaddleOCR/ccache warnings in `test_extractors.py` |
| **Reporting & Export Tests** | `.\.venv\Scripts\python.exe -m pytest tests/test_reporting_and_demo.py -v` | Windows 11, Python 3.12.14, `.venv` | `0` | `7` | `0` | `0` | `0` | Covers PDF, Excel, Audit JSON exports & run-id integrity |
| **Frontend TypeScript Check** | `Push-Location frontend; npx tsc --noEmit` | Windows 11, Node/Vite | `0` | — | `0` | — | `0` | Clean typecheck |
| **Frontend Production Build** | `Push-Location frontend; npm run build` | Windows 11, Vite 6.4.6 | `0` | — | `0` | — | `0` | `tsc -b && vite build` succeeded in 9.21s (1606 modules) |
| **Benchmark Script** | `.\.venv\Scripts\python.exe benchmarks\run_benchmark.py` | Windows 11, Python 3.12.14, `.venv` | `1` | — | `1` | — | — | **FAILED:** `AssertionError: /api/v1/workbench/findings/BQ001_boq_278/evidence returned 404` |
| **Playwright / Browser Tests** | Not configured as an automated test suite | — | — | — | — | — | — | No `playwright.config.*` or `*.spec.ts` found |

---

## 3. Mandatory Investigation: Linux Path-Containment Test Failure

- **Test:** `tests/test_inventory.py::test_safe_resolve_file_rejects_sibling_prefix_and_traversal_and_absolute`
- **Reported Symptom (Review v2):** Expected HTTP `400`, received HTTP `404` on Linux.
- **Observed on Windows:** Passes (`129 passed` includes this test).
- **Root Cause Analysis (`backend/api/routes/inventory.py` lines 26–42):**
  - Line 26: `clean = relative_path.replace("\\", "/").lstrip("/")`
  - Line 35: `target = (base_dir / sub).resolve()`
  - On **Windows**, `str(outside_abs)` is `C:\Users\...\outside.pdf`. `.lstrip("/")` leaves `C:/...` intact. `base_dir / "C:/..."` discards `base_dir`, so `target.is_relative_to(base_dir)` is `False` → raises **HTTP 400**.
  - On **Linux**, `str(outside_abs)` is `/tmp/pytest-of-.../outside.pdf`. `.lstrip("/")` **strips the leading `/`**, turning an absolute POSIX path into a relative path `tmp/pytest-of-.../outside.pdf`. Joining it to `base_dir` produces `/tmp/.../Datasets/tmp/pytest-of-.../outside.pdf`, which **is** inside `base_dir` (`target.is_relative_to(base_dir)` is `True`), so it proceeds to line 41 (`not target.exists()`) and raises **HTTP 404**.
- **Classification:** **Platform-specific path handling bug** (not a path-traversal security bypass, because `target` remains confined within `base_dir` and returns 404, but it fails the API contract of rejecting absolute paths with HTTP 400 on POSIX systems).

---

## 4. Report / Code Contradictions

1. **Benchmark Script Failure vs. Passing Pytest:** `tests/test_seeded_benchmark.py` passes, but `benchmarks/run_benchmark.py` fails with `404` on `/api/v1/workbench/findings/BQ001_boq_278/evidence`.
2. **YAML Rule Configs vs. Hard-coded Rules:** `backend/validation/rule_configs/*.yaml` now exist (10 files), and `config_loader.py` loads them, but `CP001.yaml` still has `default_severity: medium` (Minor) instead of `Advisory`, `BQ003.yaml` has `medium` instead of `Major`, and `min_input_confidence` is `None` across all 10 YAML files.
3. **Matcher Window:** `backend/matching/matcher.py:91` still defaults `chainage_tolerance_m: int = 25`, whereas PRD v3 §5 specifies `50 m` default.
4. **Frontend Review Label & Roles:** `backend/validation/models.py:90` defines `review_label = "Machine-generated, pending officer review"`, but `frontend/src/` does not render it. `SettingsPage.tsx` uses `Officer` / `Reviewer` instead of `Officer` / `Expert`.
5. **Evidence Viewer Highlighting:** PRD v3 §5 calls side-by-side highlighted source pages the "signature demo moment", but `frontend/src/components/review/EvidencePanel.tsx` has no PDF bounding-box highlighting or "page-level evidence" fallback label.
6. **Missing Documents:** Concept note, Accuracy & Limitations documentation, and updated `README.md` are still missing or out of date.

---

## 5. Critical Blockers

1. **Benchmark regression (`benchmarks/run_benchmark.py`):** Returns 404 on `BQ001_boq_278/evidence`.
2. **Evidence Viewer Highlighting (F8):** No native PDF bbox highlighting or page-level evidence fallback in the frontend.
3. **Confidence Gating & Provenance Propagation (F2/F9):** `min_input_confidence` is `None` in all 10 YAML configs; `extraction_method` and native bounding boxes are not consistently populated.
4. **Accuracy & Evaluation Deliverables (PRD §8):** No blind seeded benchmark by an independent teammate, no hand-labelled real extraction subset, and no real-discrepancy set.
5. **Linux Path-Containment Bug:** `_safe_resolve_file` returns 404 instead of 400 for absolute POSIX paths.
