# VISTAAR — RESET-6.1: Safe Demo Dataset Refresh & Confidence Verification

**Date:** 2026-12-05  
**Verdict:** **PASS** — Isolated full-dataset refresh into `processed_data_refreshed/` completed with `0.95` native PDF/Excel confidence materialized and all original/backup directories preserved untouched.

---

## 1. Execution Summary (`processed_data_refreshed/`)

- **Extraction (`407.42 s`):** `15` targeted, `15` processed, `0` skipped, `0` failed, **`183,124`** raw records.
- **Normalization (`5.47 s`):** Complete.
- **Matching (`0.15 s`):** `305` evaluations (`exact_match: 143`, `probable_match: 36`, `unmatched: 126`, `ambiguous_match: 0`).
- **Validation (`0.61 s`, `val_20261204T201513Z_0005bcb9`):** `9` executed, `1` skipped (`BQ003`), `0` findings (`0` confirmed, `0` unverified).

---

## 2. Confidence Distribution (`processed_data_refreshed/documents/*.jsonl`)

| `extraction_method` | Total | `conf == 0.95` | `conf is None` |
|---|---:|---:|---:|
| `openpyxl_dual_read` | 179,491 | 178,118 | 1,373 *(formula errors)* |
| `pymupdf_find_tables` | 676 | 676 | 0 |
| `pymupdf_text` | 650 | 650 | 0 |
| `excel_boq_header_candidate` | 1,060 | 0 | 1,060 |
| `kml_xml_parser` / `zipfile_kml_inspection` | 570 | 0 | 570 |
| `regex_tcs_schedule_candidate` / `regex_cad_structure_candidate` | 492 | 0 | 492 |
| `pptx_*` | 172 | 0 | 172 |
| `pymupdf_metadata` / `openpyxl_metadata` | 13 | 0 | 13 |
| **Total** | **183,124** | **179,444** | **3,680** |

---

## 3. Preservation Confirmation

- `processed_data/`, `backups/processed_data_20261204_235500/`, and `processed_data_full_run/` remain untouched.
