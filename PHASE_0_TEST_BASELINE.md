# Vistaar — Phase 0 Test Baseline

## 1. Test Execution
- **Exact Command**: `.venv\Scripts\python.exe -m pytest -q`
- **Working Directory**: `c:\Users\matee\OneDrive\Desktop\Vistaar`
- **Configuration**: `pyproject.toml` (`testpaths = ["tests"]`, `pythonpath = ["."]`)
- **Result**: **108 passed, 0 failed, 0 skipped** in `67.86s` (`0:01:07`)

## 2. Warnings Observed
Two non-fatal `UserWarning`s were emitted during `tests/test_extractors.py::test_pdf_extractor_preserves_pages_and_tcs_candidates`:
1. `backend/extraction/ocr.py:127`: `UserWarning: lang and ocr_version will be ignored when model names or model directories are not None.` (from `PaddleOCR(...)`).
2. `paddle/utils/cpp_extension/extension_utils.py:712`: `UserWarning: No ccache found...`

## 3. Test Suite Coverage Map
- **API & Health**: `test_api.py`, `test_projects_api.py`, `test_formula_error_api.py`
- **Inventory & Extraction**: `test_inventory.py`, `test_extractors.py`, `test_extraction_pipeline.py`, `test_ocr_foundation.py`, `test_ocr_layout_table.py`
- **Normalization & Matching**: `test_normalization.py`, `test_matching.py`, `test_xd001_matching_regression.py`
- **Validation & Rules**: `test_validation_rules.py`, `test_bq001_regression.py`, `test_bq002_regression.py`, `test_irc001_regression.py`, `test_confidence_system.py`, `test_finding_confidence_gating.py`
- **Workbench & Formula Errors**: `test_workbench.py`, `test_formula_error_audit.py`, `test_formula_error_grouper.py`, `test_formula_error_reviews.py`
- **Reporting, Demo & Bootstrap**: `test_reporting_and_demo.py`, `test_bootstrap.py`, `test_config.py`, `test_seeded_benchmark.py`
- **AI Foundation**: `test_ai_foundation.py` (mocked/synthetic)
