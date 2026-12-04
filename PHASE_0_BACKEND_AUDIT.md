# Vistaar — Phase 0 Backend Audit

## 1. Repository Baseline
- **Branch**: `main` (tracking `origin/main`)
- **Commit Hash**: `cadfbadd39bc882fd81b99a4e38b08f1ebd6847f`
- **Working Tree**: Clean except for `M frontend/src/components/Sidebar.tsx` and untracked `.freebuff/`
- **Runtime**: Python `3.12.14` (`.venv\Scripts\python.exe`), `pytest 8.4.2`
- **Core Dependencies** (`pyproject.toml`): `fastapi>=0.115.0,<1.0.0`, `uvicorn[standard]>=0.30.0,<1.0.0`, `pydantic>=2.9.0,<3.0.0`, `pydantic-settings>=2.5.0,<3.0.0`, `pymupdf>=1.24.0,<2.0.0`, `openpyxl>=3.1.5,<4.0.0`, `python-pptx>=1.0.2,<2.0.0`. Dev: `httpx`, `pytest`.

## 2. Backend Architecture & Entry Points
- **Entry Point**: `backend/main.py` (`create_app()`, `app`) using FastAPI with `lifespan` hydration of `WorkbenchStore` when `VISTAAR_DEMO_MODE=true`.
- **Configuration**: `backend/config.py` (`Settings`, `get_settings()`) via `pydantic-settings` (`VISTAAR_` prefix, `.env` support). Default `verification_confidence_threshold = 0.80`.
- **API Routers** (`backend/api/routes/`):
  - `health.py`: `GET /health`
  - `inventory.py`: `GET /api/v1/inventory`, `GET /api/v1/inventory/file`, `GET /api/v1/inventory/uploads`, `POST /api/v1/inventory/upload`
  - `extraction.py`: `POST /run`, `GET /status`, `GET /preview`, `GET /summary`, `GET /records`
  - `normalization.py`: `POST /run`
  - `validation.py`: `GET /rules`, `GET /latest`, `POST /run`
  - `workbench.py`: `GET /findings`, `GET /findings/{finding_id}`, `GET /findings/{finding_id}/evidence`, `POST /findings/{finding_id}/review`, `GET /findings/{finding_id}/audit`, `POST /findings/{finding_id}/correct`, `GET /findings/{finding_id}/corrections`, `GET /dashboard`
  - `formula_errors.py`: 8 endpoints for grouped formula-error summary, list, detail, review, and batch review
  - `reporting.py`: `POST /api/v1/reports/pdf`, `POST /api/v1/reports/excel`, `POST /api/v1/reports/audit`, `GET /api/v1/demo/status`, `POST /api/v1/demo/reset`, `GET /api/v1/reports/download/{filename}`
  - `projects.py`: 6 endpoints for project CRUD, selection, and archiving
  - `ai.py`: 6 endpoints for AI status, document understanding, observations, candidates, and review

## 3. Technical Risk Investigation
1. **Inventory Path Containment (`backend/api/routes/inventory.py`)**:
   - `_safe_resolve_file` (line 32) checks `if not str(target).startswith(str(base_dir)):`. String-prefix checks are vulnerable to sibling-directory prefix bypasses (e.g. `Datasets_other` vs `Datasets`). Should use `target.is_relative_to(base_dir)`.
2. **Report/Export Run-ID Traceability (`processed_data/`)**:
   - `processed_data/validation/validation_report.json` has `run_id: val_20261203T152827Z_71e4f803` (Dec 3), whereas `processed_data/exports/` contains artifacts stamped `val_20261201T205201Z_7c538949` (Dec 1). Cached exports are stale relative to the latest validation run.
3. **Chainage Tolerances (`backend/validation/rules/chainage_rules.py`)**:
   - `CH001` (`curr_start > prev_end`) and `CH002` (`curr_start < prev_end`) enforce a strict `0 m` tolerance at `Severity.HIGH`. Any sub-metre rounding difference between segments triggers a HIGH finding.
4. **IRC-001 Provisional Status (`backend/validation/rules/irc_rules.py`)**:
   - Explicitly marked `standards_verification_status="Provisional / Unverified"` and `clause_number="Not independently verified"`. Thresholds (VUP >= 20.0 m, LVUP >= 12.0 m, SVUP >= 7.0 m) are DPR-derived from Schedule D p.2 and Schedule B p.7 Table 1, emitting `VerificationStatus.UNVERIFIED` findings.
5. **BQ003 Coverage (`backend/validation/rules/boq_rules.py`)**:
   - `BQ003` skips whenever no unambiguous BOQ `km`/`kms` total-length items map 1:1 to TCS segments. In the latest real-data run, `BQ003` was `skipped`.
6. **AI / LLM Dependency (`backend/ai/`)**:
   - `backend/ai/service.py` is disabled without an API key; all tests in `tests/test_ai_foundation.py` use mocked/synthetic fixtures. No external LLM calls are made.
7. **Provenance & Confidence Gating (`backend/provenance/models.py`, `backend/validation/engine.py`)**:
   - `SourceLocator` preserves `page`, `table_index`, `sheet`, `sheet_state`, `cell`, `row`, `col`, `slide`, `shape_index`, `kml_file`, `placemark_index`, `placemark_name`, and `chainage_context`. `apply_confidence_gate` enforces `verification_confidence_threshold` (default `0.80`).
8. **Officer Decisions & Audit Trail (`backend/workbench/store.py`)**:
   - SQLite-backed (`processed_data/vistaar_workbench.db`) append-only audit trail and manual correction history.

## 4. Real-Data Evidence (`processed_data/`)
- **Latest Extraction Summary** (`processed_data/latest_summary.json`, `run_id: run_20261202T130015Z_1dda9ded`):
  - `total_documents_targeted`: 1 (`Cost Estimate - Road works (R4) (15.09.2026).xlsx`)
  - `processed_count`: 1, `skipped_count`: 0, `failed_count`: 0
  - `records_extracted`: 155,940
  - `engineering_candidates_extracted`: 1,060
  - `formula_errors_detected`: 1,321
- **Latest Validation Report** (`processed_data/validation/validation_report.json`, `run_id: val_20261203T152827Z_71e4f803`):
  - `total_findings`: 1 (`XD001`: 1 finding)
  - `executed` with 0 findings: `CH001`, `CH002`, `CH003`, `XD002`, `BQ001`, `BQ002`, `CP001`, `IRC001`
  - `skipped`: `BQ003` ("No unambiguous BOQ total-length or per-structure-count items mapped to Schedule B/TCS quantities.")
- **Note on Evaluation**: No labelled ground-truth evaluation set is present in `processed_data/`; precision/recall/accuracy metrics are not claimed.
