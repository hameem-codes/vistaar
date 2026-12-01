# Vistaar — Extraction, Normalization & Known Limitations

## 1. Format-Specific Extraction Methodology
- **PDF (`pymupdf`):** Extracts text page-by-page without default OCR. Raster/image-only pages (`page:1` in Traffic Survey Report, `page:133` in Pavement Design Report) are explicitly marked `extraction_status = "empty"`. `find_tables()` runs on reports and schedules (`570` tables extracted) and is intentionally skipped on large CAD drawing categories (`Plan & Profile`, `Road Furniture`, `TCS` drawings) to avoid vector-line hangs.
- **Excel (`openpyxl`):** Dual-pass `read_only=True` extraction (`data_only=True` for cached values, `data_only=False` for formulas) across both **visible and hidden** sheets. Formula errors (`#REF!`, `#N/A`, `#DIV/0!`, `#VALUE!`) are isolated as `ContentType.FORMULA_ERROR` (`1,373` total: `1,321` in `Cost Estimate`, `52` in `Curve Reports`) and never treated directly as engineering defects.
- **PowerPoint (`python-pptx`):** Extracts slide text (`39` slides, `1` image-only `slide:37`) and tables (`32` tables).
- **KMZ (`zipfile` + `ElementTree`):** Parses embedded KML placemarks (`569`), geometry types, coordinates, and chainage labels, rejecting malformed archives/XML cleanly.

## 2. Normalization & Context Safeguards
- **Chainage Systems Never Mixed:** `Schedule A` (`114` existing structures on `km 118+745`–`175+100`) is tagged `ChainageSystem.EXISTING`; `Plan & Profile` (`179` unique proposed structures) and `Schedule B` (`125` proposed structures) are tagged `ChainageSystem.DESIGN` (`km 116+670`–`172+900`).
- **Duplicate Reconciliation:** `252` raw TCS segments (`126` `TCS Schedule` + `126` `Schedule B`) reconcile 1:1 into `126` canonical `TcsSegment` records (`56,230 m`), preserving both `source_refs`. `240` raw `Plan & Profile` structure detections collapse into `179` unique entities (`61` sheet-boundary duplicates merged).

## 3. Known Limitations & Assumptions
1. **Excel Column-Index Rows in BOQ Extraction:** Four `Cost Estimate` abstract sheets include a numeric column-index row (`4 | 2 | 3 | 5 | 6 | 7`) directly below the header row, which `excel_boq_header_candidate` extracts as a `BoqItem`, producing 4 false-positive `BQ001` findings.
2. **Measurement-Sheet Height Bands (`BQ002`):** Repeated height-band rows (`1.00 m Height above GL`, etc.) across chainage blocks on `MES Retaining wall` sheets trigger `64` `unverified` `BQ002` alerts for officer review.
3. **Multi-Type `Schedule B` Pages:** `60` `Schedule B` bridge/culvert rows on pages mixing multiple structure types remain `normalized_type = "OTHER"`, leaving them `unmatched` in deterministic matching rather than guessing.
4. **No Labelled Ground-Truth for Full NH-753B:** Because the raw NH-753B package has no pre-labelled defect ground truth, precision/recall metrics are measured on the isolated seeded benchmark (`benchmarks/run_benchmark.py`), not claimed as full-dataset accuracy.
5. **Evidence Lookup Latency:** Scanning `Cost Estimate` JSONL (`155,940` lines) takes ~`958 ms` per evidence request; an offset index would reduce this to `< 10 ms`.
