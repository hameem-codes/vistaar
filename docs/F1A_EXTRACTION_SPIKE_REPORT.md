# VISTAAR — F1a: Day-1 Extraction Spike Report

**Date:** 2026-12-05  
**Dataset:** NH-753B (GJ/MH Border – Sagbara – Dediapada – Netrang Section, 15 files)  
**Evidence Source:** `processed_data_full_run/latest_summary.json`, `processed_data_full_run/normalized/`, `docs/FULL_DATASET_REGENERATION_REPORT.md`, `docs/P1_2_2_MATCHING_AND_ZERO_FINDING_AUDIT.md`

---

## 1. Executive Summary

- **Can Vistaar reliably extract required P0 information?** **Yes, for parser-first schedules, Excel BOQs, and alignment data.** All **15/15** NH-753B documents completed extraction (`183,124` raw records in `435.16 s`) with `0` failures.
- **Primary Demo Path:** Technical Schedules (`Schedule A–D`, `TCS Schedule`), `Plan & Profile`, and `Cost Estimate` Excel workbooks extract cleanly into **126** TCS segments, **418** structures (`179` Plan & Profile, `114` Schedule A, `125` Schedule B), and **1,160** BOQ items.
- **External LLM Necessity:** **Not required for P0.** Deterministic parser-first extraction (PyMuPDF + `openpyxl` + CPU PaddleOCR fallback + `python-pptx` + KMZ XML) handles all P0 document types locally with zero external API calls.

---

## 2. Dataset Inventory (15 Targeted Documents)

| File Name | Category | Status | Raw Records |
|---|---|---|---|
| `Cost Estimate - Road works (R4) (15.09.2026).xlsx` | `cost_estimate` | `success` | 155,940 |
| `Curve Reports NH-753B.xlsx` | `curve_report` | `success` | 24,613 |
| `NH-753B Alignment R11.kmz` | `alignment_kmz` | `success` | 570 |
| `NH-753B Traffic Survey Report.pdf` | `traffic_survey_report` | `success` | 445 |
| `NH 753B - Plan & Profile.pdf` | `plan_and_profile` | `success` | 324 |
| `Schedule B (NH-753B).pdf` | `technical_schedule` | `success` | 272 |
| `NH 753B - Pavement Design Report.pdf` | `pavement_design_report` | `success` | 235 |
| `NH 753B Draft DPR (Main Report)-R1.pdf` | `dpr_report` | `success` | 201 |
| `PATSC PPT (NH-753B) Netrang-Sagbara (R02).pptx` | `presentation` | `success` | 172 |
| `TCS Schedule NH-753B (02-09-2026).pdf` | `tcs_schedule` | `success` | 137 |
| `Schedule C (NH-753B).pdf` | `technical_schedule` | `success` | 64 |
| `Netrang Road Furniture Drawing.pdf` | `road_furniture_drawing` | `success` | 59 |
| `Schedule A (NH-753B).pdf` | `technical_schedule` | `success` | 53 |
| `NH 753B TCS -02-09-2026.pdf` | `typical_cross_section` | `success` | 21 |
| `Schedule D (NH-753B).pdf` | `technical_schedule` | `success` | 18 |
| **Total (15 targeted, 15 processed, 0 skipped, 0 failed)** | — | — | **183,124** |

---

## 3. Extraction Architecture & Methods

- **Excel (`.xlsx`):** `openpyxl` direct cell reading (`Cost Estimate`, `Curve Reports`).
- **PDF (`.pdf`):** PyMuPDF native text & table extraction first; CPU PaddleOCR (`PP-OCRv5_mobile_det` / `en_PP-OCRv5_mobile_rec`) fallback for scanned pages.
- **PowerPoint (`.pptx`):** `python-pptx` slide/table extraction (`PATSC PPT`).
- **KMZ (`.kmz`):** XML placemark extraction (`NH-753B Alignment R11.kmz`).

---

## 4. Raw Records vs Normalized Entities vs Validated Facts

- **Raw Records (`183,124`):** Every extracted cell, text block, slide element, or placemark (e.g., `155,940` Excel cells in `Cost Estimate`). Raw records are **not** semantic engineering facts.
- **Normalized Entities:** `126` unique TCS segments, `418` structures (`179` PP, `114` Sch A, `125` Sch B), `1,160` BOQ items.
- **Matched Entities:** `305` left-hand evaluations (`126` TCS exact matches; `17` exact + `36` probable + `126` unmatched PP->Sch B structures).

---

## 5. Reliability, Provenance & Known Limitations

- **Provenance:** File name, page/sheet/cell/slide references, and raw values are preserved on extracted records.
- **Confirmed Gaps:**
  1. Per-fact `confidence` is `None` for native-text/Excel records (PRD v3 expects `0.95` default, `0.85` OCR cap, `0.80` gate threshold).
  2. `extraction_method` is not uniformly propagated to all normalized records.
  3. Bounding boxes are available for OCR lines only, not native-text PDF tables.
  4. `BQ003` skips on NH-753B because no unambiguous `km` total-length BOQ items are mapped.
  5. **F13 (Drawing/GAD extraction)** is **deferred**; CAD drawing categories are not parsed for geometric dimensions.
  6. Precision/recall on real unseeded NH-753B discrepancies is **unavailable** (no hand-labelled ground-truth set exists yet).

---

## 6. LLM Necessity Decision

- **Decision:** **Do NOT use an external LLM for P0 extraction.**
- **Rationale:** Parser-first extraction already processes 15/15 documents locally. Keeping `GEMINI_API_KEY` disabled guarantees zero external DPR data transmission and full compliance with local-only data-handling rules.

---

## 7. Scope-Cut Recommendation

- **Keep for Hackathon (P0/P1):** Technical Schedules (`A–D`, `TCS Schedule`), `Plan & Profile`, `Cost Estimate` Excel, `CH001–CH003`, `XD001–XD002`, `BQ001–BQ002`, `CP001`, `IRC001` (provisional).
- **Improve Before Code Freeze:** Populate per-fact confidence (`0.95` native / `0.85` OCR cap / `0.80` gate), `extraction_method` propagation, and `F10` rules-as-data.
- **Defer to P2/P3:** `F13` Drawing/GAD geometric extraction, `F14` optional LLM observation drafting, and Vision-model title-block parsing.

---

## 8. Reproducible Commands

```powershell
$env:VISTAAR_PROCESSED_DATA_DIR="C:\Users\matee\OneDrive\Desktop\Vistaar\processed_data_full_run"
# Extraction + Normalization + Matching + Validation verified in P1.2 / P1.2.1
```
