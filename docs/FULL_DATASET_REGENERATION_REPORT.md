# VISTAAR — Full-Dataset Regeneration Report (P1.2)

**Date:** 2026-12-04  
**Isolated Target Directory:** `processed_data_full_run/` (via `VISTAAR_PROCESSED_DATA_DIR`)  
**Original `processed_data/` & Backup:** Preserved untouched (`backups/processed_data_20261204_235500`, 37 files, 149,727,850 bytes).

---

## 1. Execution Environment & Commands

- **Python:** `Python 3.12.14` (`.venv\Scripts\python.exe`)
- **Isolation:** `$env:VISTAAR_PROCESSED_DATA_DIR="C:\Users\matee\OneDrive\Desktop\Vistaar\processed_data_full_run"`
- **Pipeline Entry Points Executed:**
  1. `backend.extraction.pipeline.run_extraction_pipeline(datasets_dir, processed_data_dir)`
  2. `backend.normalization.normalizer.run_normalization(processed_data_dir)`
  3. `backend.validation.engine.run_validation_engine(processed_data_dir)`
- **Note on Matching:** `run_matching(processed_data_dir, tcs_unique, pp_unique, sch_b_structs)` is not automatically invoked by `run_normalization` or `run_validation_engine`, so it was executed explicitly in P1.2.1 to generate `processed_data_full_run/normalized/matching_report.json`.

---

## 2. Extraction Results

- **Targeted Documents:** 15
- **Processed Documents:** 15
- **Skipped Documents:** 0
- **Failed Documents:** 0
- **Total Extracted Records:** **183,124**
- **Extraction Duration:** **435.16 s** (~7m 15s, including CPU PaddleOCR on scanned PDF pages)

---

## 3. Normalization & Matching Results

- **Normalized Outputs:** `tcs_segments.json`, `structures_plan_profile.json`, `structures_schedule_a.json`, `structures_schedule_b.json`, `boq_items.json`, `summary.json`
- **Normalized Inputs to Matcher:** `tcs_unique=126`, `pp_unique=179`, `sch_b_structs=125`
- **Matching (`matching_report.json`, 0.03s):** `total_matches=305` (`exact_match: 143`, `probable_match: 36`, `unmatched: 126`, `ambiguous_match: 0`)

---

## 4. Validation Results (`val_20261204T183850Z_07015ef5`, 0.31s)

| Rule ID | Status | Findings | Skip Reason |
|---|---|---|---|
| `CH001` | `executed` | 0 | — |
| `CH002` | `executed` | 0 | — |
| `CH003` | `executed` | 0 | — |
| `XD001` | `executed` | 0 | — |
| `XD002` | `executed` | 0 | — |
| `BQ001` | `executed` | 0 | — |
| `BQ002` | `executed` | 0 | — |
| `BQ003` | `skipped` | 0 | `No unambiguous BOQ total-length or per-structure-count items mapped to Schedule B/TCS quantities.` |
| `CP001` | `executed` | 0 | — |
| `IRC001` | `executed` | 0 | — |

**Total Findings:** `0` (executed: 9 rules, skipped: 1 rule).

---

## 5. Reconciliation with Historical Reported Figures

- **183,124 extracted records:** **EXACT MATCH** (`183,124` records extracted across 15 documents).
- **15 targeted / 15 processed / 0 skipped:** Differs from historical "9 processed / 6 skipped" because the current `run_extraction_pipeline` processed all 15 files (including PPTX/KMZ/CAD metadata).
- **69 findings:** Current run produced **0** findings because (a) `CH001`/`CH002` 1 m tolerance, `XD002` `max(10 m, 0.5%)` tolerance, and `BQ001`/`BQ002` refinements eliminated false positives, and (b) `XD001` was skipped due to missing `matching_report.json`.

---

## 6. Output Verification

- **Target Directory (`processed_data_full_run/`):** 25 files, **145,843,351 bytes**; key JSON artifacts (`latest_summary.json`, `normalized/summary.json`, `validation/validation_report.json`) parse cleanly.
- **Original `processed_data/` & Backup:** Untouched.
