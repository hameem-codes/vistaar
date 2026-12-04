# VISTAAR — P2.3B2.3: Native Extraction Confidence Assignment Report

**Date:** 2026-12-05  
**Scope:** Assigned PRD v3 native extraction policy confidence (`0.95`) to supported native PDF and Excel records while preserving `None` for metadata, empty pages, formula errors, and unsupported records.

---

## 1. Files & Functions Modified

- **`backend/extraction/pdf_extractor.py` (`PdfExtractor.extract`):**
  - `pymupdf_text` (`ExtractionStatus.SUCCESS`): `confidence = 0.95`
  - `pymupdf_find_tables` (`ExtractionStatus.SUCCESS`): `confidence = 0.95`
  - `pymupdf_text` (`ExtractionStatus.EMPTY`) & `pymupdf_metadata`: remain `confidence = None`
- **`backend/extraction/excel_extractor.py` (`ExcelExtractor.extract`):**
  - `openpyxl_dual_read` (`ContentType.CELL`, `ExtractionStatus.SUCCESS`): `confidence = 0.95`
  - `ContentType.FORMULA_ERROR` & `openpyxl_metadata`: remain `confidence = None`
- **`tests/test_extractors.py`:** Updated `test_pdf_extractor_preserves_pages_and_tcs_candidates` to assert `page_texts[0].confidence == 0.95`.

---

## 2. Test Results

- **Command:** `.venv\Scripts\pytest.exe -q tests/test_extractors.py tests/test_confidence_system.py tests/test_finding_confidence_gating.py`
- **Exit Code:** `0`
- **Result:** **10 passed, 2 warnings in 25.43s**
