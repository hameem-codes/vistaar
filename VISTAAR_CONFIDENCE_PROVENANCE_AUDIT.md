# Vistaar — Extraction Confidence & Provenance Audit (Task 09E-4)

## 1. Extraction Pipeline Architecture
1. **Extractors** (`backend/extraction/pdf_extractor.py`, `excel_extractor.py`, `pptx_extractor.py`, `kmz_extractor.py`, `ocr.py`) emit `ExtractedRecord` items into per-document JSONL files tracked by `manifest.json` (with content-based SHA-256 `file_fingerprint`).
2. **Normalisation** (`backend/normalization/normalizer.py`, `chainage.py`) converts raw strings into `ChainageReference`, `TcsSegment`, `StructureEntity`, `BoqItem`, and `ProjectAlignment` with `DocumentReference` (`document_id`, `file_name`, `relative_path`, `source_locator`).
3. **Matching & Validation** (`backend/matching/`, `backend/validation/engine.py`) run deterministic rules (`CH001–CH003`, `XD001–XD002`, `BQ001–BQ003`, `CP001`, `IRC001`) and emit `ValidationFinding` records with `verification_status` (`confirmed` / `unverified` / `skipped`).
4. **AI Observations** (`backend/ai/service.py`) persist `AIObservation` records in `vistaar_ai.db` with `verification_status="unverified"` and `model_confidence: float | None`.

## 2. Confidence Calculation Matrix
| Extraction Method | PRD Target | Current Implementation | Gap |
|---|---|---|---|
| Native PDF / Excel cell | `0.95` default (reduced on ambiguous header) | Not explicitly scored on `ExtractedRecord`; deterministic rules gate on ambiguity/missing fields | Add explicit `extraction_confidence` (`0.95` native) |
| OCR text (`PaddleOCREngine` / `TesseractLocalEngine`) | Engine word confidence, capped at `0.85` | `PaddleOCREngine` returns raw average `rec_scores` (`OCRPageResult.confidence`); `TesseractLocalEngine` returns `None` | Cap OCR confidence at `0.85` (`min(raw_conf, 0.85)`) |
| LLM structured text | Agreement + schema validation; disagreement capped at `0.5` | `AIObservation.model_confidence` stores raw model-reported score; `verification_status` forced `"unverified"` | Enforce schema/agreement cap (`0.5` on disagreement) |
| Drawing vision | Capped at `0.7` unless corroborated | Deferred (`F13`) | Deferred |
| Verification threshold | `0.80` configurable | Ambiguity flags (`is_ambiguous`) & `VerificationStatus.UNVERIFIED` used instead of numeric threshold | Add configurable `verification_confidence_threshold = 0.80` in `Settings` |

## 3. Provenance Completeness Matrix
- **Preserved**: `document_id`, `file_fingerprint` (SHA-256), `page`/`sheet`/`cell` (`SourceLocator`), `OCRLineBox.bbox` + `image_width`/`image_height`, `raw_value` + `normalized_metres`, `verification_status`.
- **Gaps**: `extraction_method` (`native_text` vs `ocr`) and `OCRPageResult.confidence` are not yet propagated onto `DocumentReference` / `ExtractedRecord.metadata` for all downstream consumers.

## 4. Confidence Inheritance & Safety
- Ambiguous chainages (`is_ambiguous=True`) and unmapped BOQ items (`BQ003`) never silently produce confirmed defects.
- AI observations (`vistaar_ai.db`) never auto-create `ValidationFinding` records and remain `verification_status="unverified"` even when accepted by an officer.

## 5. Calibration Status
- **Hand-labelled extraction subset & per-band calibration**: **Absent** (no hand-labelled ground-truth calibration dataset exists in the repository; `0.80` threshold is a PRD specification, not empirically calibrated).

## 6. Prioritised Implementation Plan
1. **P1**: Propagate `extraction_method` and capped `extraction_confidence` (`0.95` native, `min(conf, 0.85)` OCR) onto `ExtractedRecord.metadata`.
2. **P1**: Add `verification_confidence_threshold: float = 0.80` to `Settings` and inherit `min(input_confidences)` on `ValidationFinding`.
3. **P2**: Build a small hand-labelled ground-truth subset to calibrate per-field and per-band accuracy.
