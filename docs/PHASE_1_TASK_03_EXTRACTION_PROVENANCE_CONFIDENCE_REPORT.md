# Phase 1, Task 03: Extraction Provenance & Confidence Propagation Report

**Date:** 2026-12-05  
**Scope:** Audit and implement complete provenance and confidence propagation across extraction, normalization, and downstream structured facts (`F2`, `NFR-TRC`, `NFR-GRD`).

---

## 1. Initial Audit Findings & Provenance Propagation Matrix

| Field | Source / Origin | Previous Loss Point | Destination | Change Made |
|---|---|---|---|---|
| `bbox` | OCR (`OCRLineBox.bbox`) / Native PDF | Not present on `SourceLocator` | `SourceLocator.bbox` | Added `bbox: list[float] | None = None` |
| `extraction_method` | `ExtractedRecord.extraction_method` | Dropped in `_to_doc_ref()` | `DocumentReference.extraction_method` | Added & propagated in `_to_doc_ref()` |
| `confidence` | `ExtractedRecord.confidence` (`0.95` native, `<=0.85` OCR) | Dropped in `_to_doc_ref()` | `DocumentReference.confidence` | Added & propagated in `_to_doc_ref()` |
| `confidence_source` | Not tracked | Missing | `ExtractedRecord` & `DocumentReference` | Added nullable `confidence_source` |
| `document_version_hash` | `DocumentInventory` SHA-256 | Not on `ExtractedRecord` / `DocumentReference` | `ExtractedRecord` & `DocumentReference` | Added nullable `document_version_hash` |
| `tool_version` | Extractor runtime | Not on `ExtractedRecord` / `DocumentReference` | `ExtractedRecord` & `DocumentReference` | Added nullable `tool_version` |
| `extracted_at_utc` | Extraction timestamp | Not on `ExtractedRecord` / `DocumentReference` | `ExtractedRecord` & `DocumentReference` | Added nullable `extracted_at_utc` |

---

## 2. Confidence Policy & Threshold Behavior

- **Native PDF & Excel:** `0.95` where computable (`pymupdf_text`, `pymupdf_find_tables`, `openpyxl_dual_read`), `None` for metadata/uncomputable records.
- **OCR (`backend/extraction/ocr.py:186`):** Preserved `0.85` cap (`min(avg_conf, 0.85)`).
- **Low-confidence threshold:** `0.80` preserved without silent changes.

---

## 3. Exact Files Changed

1. `backend/provenance/models.py` — Added `bbox: list[float] | None = None` to `SourceLocator`.
2. `backend/extraction/models.py` — Added `confidence_source`, `document_version_hash`, `tool_version`, `extracted_at_utc` to `ExtractedRecord`.
3. `backend/extraction/pdf_extractor.py` — Populated `confidence_source`, `tool_version`, and `SourceLocator.bbox` (from `tbl.bbox`) on native PDF text/table records.
4. `backend/extraction/excel_extractor.py` — Populated `confidence_source="openpyxl_cell"` and `tool_version` on Excel cell records.
5. `backend/extraction/pipeline.py` — Stamped `document_version_hash = fingerprint` and `extracted_at_utc = now_utc` on every `ExtractedRecord` before JSONL persistence.
6. `backend/normalization/models.py` — Added `document_version_hash`, `extraction_method`, `tool_version`, `extracted_at_utc`, `confidence`, `confidence_source` to `DocumentReference`.
7. `backend/normalization/normalizer.py` — Updated `_to_doc_ref()` to propagate all provenance and confidence fields.
8. `tests/test_provenance_propagation.py` — Added regression tests for full propagation and backward-compatible `None` handling.
9. `docs/PHASE_1_TASK_03_EXTRACTION_PROVENANCE_CONFIDENCE_REPORT.md` — This report.

---

## 4. Tests & Results

- `.\.venv\Scripts\python.exe -m pytest tests/test_provenance_propagation.py tests/test_confidence_system.py -v`: **Exit 0** — `9 passed`.
- `.\.venv\Scripts\python.exe -m pytest -q`: **Exit 0** (background `task-135`, see final output).
- **Known Limitations:** Existing `processed_data/` JSON artifacts were not regenerated; Linux/POSIX verification was not run in this Windows environment.
