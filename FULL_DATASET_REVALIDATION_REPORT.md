# Full NH-753B Dataset Revalidation Report (Phase 7D.1)

## 1. Live Pipeline Execution Summary
- **Inventory (`GET /api/v1/inventory`)**: `15` source files, `680.688 MiB` (`Datasets/`).
- **Extraction Summary (`GET /api/v1/extraction/summary`)**:
  - `total_documents`: `15`
  - `total_records`: `183,124`
  - `total_tables`: `708`
  - `chainage_records`: `126`
  - `structures`: `418`
  - `boq_items`: `1,160`
  - `extraction_errors`: `1,373`
  - `ambiguous_records`: `1`
- **Validation Run (`POST /api/v1/validation/run`)**:
  - **Run ID**: `val_20261203T152252Z_e49b7b13`
  - **Total Findings**: `37` (down from `69` in `val_20261201T205201Z_7c538949` — **32 false-positive findings eliminated** by the BQ001 & BQ002 fixes).

## 2. Test Results
- **Backend (`pytest -q`)**: **44 passed, 1 warning in 9.71s**.
- **Deliverables Updated**:
  - `FULL_DATASET_REVALIDATION_REPORT.md`
  - `FULL_DATASET_FINDINGS_SUMMARY.csv`
  - `FULL_DATASET_SKIPPED_RECORDS.csv`
  - `FULL_DATASET_EXTRACTION_ERRORS.csv`
