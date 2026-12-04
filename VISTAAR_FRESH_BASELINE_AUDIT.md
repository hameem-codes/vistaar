# Vistaar — Fresh Repository Baseline Audit (Task 00)

## 1. Repository Structure & Actual Architecture
- **Backend (`backend/`)**: FastAPI (`backend/main.py`) with routers in `backend/api/routes/` (`health`, `inventory`, `extraction`, `normalization`, `validation`, `workbench`, `reporting`, `formula_errors`, `projects`, `ai`).
- **Frontend (`frontend/`)**: React + TypeScript + Vite SPA (`frontend/src/App.tsx`, `frontend/src/api/vistaar.ts`) with 9 navigation sections (`Overview`, `Documents`, `Extraction`, `Validation`, `Findings`, `Review Workbench`, `Reports`, `Settings`, `Projects`).
- **Persistence**: SQLite databases under `processed_data_dir` (`vistaar_projects.db`, `vistaar_workbench.db`, `vistaar_ai.db`) + JSON/JSONL artifacts.
- **OCR**: `PaddleOCREngine` (`paddlepaddle==3.3.1` CPU, `paddleocr==3.8.0`, `PP-OCRv5_mobile_det` + `en_PP-OCRv5_mobile_rec`, `enable_mkldnn=False`) + `TesseractLocalEngine` fallback (`tesseract` executable not installed on host).

## 2. F1–F18 Requirement Matrix
- **F1–F5, F7–F12, F15–F16, F18**: Implemented and covered by automated unit/integration tests (`105 passed` in `pytest -q`).
- **F6 (BOQ)**: `BQ001` and `BQ002` active; `BQ003` explicitly skipped on NH-753B when RECAP lump sums cannot be unambiguously mapped.
- **F13 (Drawing/GAD extraction)**: Deferred (CAD drawing table detection skipped).
- **F14 (LLM observation drafting)**: Implemented in `backend/ai/` with `GeminiFreeProvider`; disabled by default without `VISTAAR_AI_API_KEY`.
- **F17 (Officer/Expert role switch & reviewer identity)**: Local UI role + optional `reviewer` field; authentication/RBAC not implemented.

## 3. Confidence & Provenance Source-to-Finding Trace
- `Settings.verification_confidence_threshold = 0.80` exists in `backend/config.py`.
- `OCRPageResult` caps `PaddleOCREngine` confidence at `0.85` while preserving `raw_confidence`.
- **Gap**: `ValidationFinding` does not yet compute `finding_confidence = min(contributing_fact_confidences, entity_match_confidence)` or automatically gate `VerificationStatus.CONFIRMED` on `verification_confidence_threshold`.

## 4. Local AI Reality Check
- **Local OCR**: `PaddleOCREngine` is installed, downloaded (`PP-OCRv5_mobile_det`, `en_PP-OCRv5_mobile_rec`), and verified with real CPU inference.
- **Local LLM**: No local LLM runtime (e.g., Ollama/llama.cpp) or local LLM weights are installed; `backend/ai/provider.py` uses `GeminiFreeProvider` (external free-tier REST, disabled without API key) and mocked providers in tests.

## 5. Verification Results (Current Repository)
- **`pytest -q`**: `105 passed, 2 warnings in 63.85s` (**PASS**).
- **Frontend (`tsc -b && vite build`)**: Exit code `0` (**PASS**).
- **`git diff --check`**: Exit code `0` (**PASS**).

## 6. Recommended First Implementation Task
- **Next Task**: Implement `finding_confidence` inheritance (`min(contributing_fact_confidences, entity_match_confidence)`) on `ValidationFinding` and wire `Settings.verification_confidence_threshold` (`0.80`) into `backend/validation/engine.py`.
