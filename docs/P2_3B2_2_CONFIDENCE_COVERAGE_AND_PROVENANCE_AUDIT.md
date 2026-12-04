# VISTAAR — P2.3B2.2: Confidence Coverage & Provenance Audit

**Date:** 2026-12-05  
**Dataset Inspected:** `processed_data_full_run/documents/*.jsonl` (183,124 records across 15 documents)

---

## 1. Measured Confidence & Provenance Coverage

| Format & `extraction_method` | Total Records | `with_conf` | `none_conf` | `with_method` |
|---|---:|---:|---:|---:|
| `xlsx:openpyxl_dual_read` | 179,491 | 0 | 179,491 | 179,491 |
| `xlsx:excel_boq_header_candidate` | 1,060 | 0 | 1,060 | 1,060 |
| `xlsx:openpyxl_metadata` | 2 | 0 | 2 | 2 |
| `pdf:pymupdf_find_tables` | 676 | 0 | 676 | 676 |
| `pdf:pymupdf_text` | 650 | 0 | 650 | 650 |
| `pdf:regex_tcs_schedule_candidate` | 252 | 0 | 252 | 252 |
| `pdf:regex_cad_structure_candidate` | 240 | 0 | 240 | 240 |
| `pdf:pymupdf_metadata` | 11 | 0 | 11 | 11 |
| `kmz:kml_xml_parser` | 569 | 0 | 569 | 569 |
| `kmz:zipfile_kml_inspection` | 1 | 0 | 1 | 1 |
| `pptx:pptx_boq_table_candidate` | 100 | 0 | 100 | 100 |
| `pptx:python_pptx_shapes` | 71 | 0 | 71 | 71 |
| `pptx:python_pptx_metadata` | 1 | 0 | 1 | 1 |
| **Total** | **183,124** | **0** | **183,124** | **183,124** |

- **Provenance (`extraction_method`):** **100%** (`183,124 / 183,124`) populated.
- **Numeric `confidence`:** **0%** (`0 / 183,124`) populated — all raw records currently carry `confidence=None`.

---

## 2. Officer-Facing Behavior & Remaining Gap

- Because `apply_confidence_gate` treats `None` confidence as `UNVERIFIED`, any finding derived from these raw records is safely routed to `VerificationStatus.UNVERIFIED` rather than being counted as `CONFIRMED`.
- **Smallest Next Task:** Populate `0.95` policy confidence in `pdf_extractor.py` (`pymupdf_find_tables`, `pymupdf_text`) and `excel_extractor.py` (`openpyxl_dual_read`, `excel_boq_header_candidate`) where PRD v3 native-table/Excel policy applies, while keeping `None` for unsupported/metadata records.
