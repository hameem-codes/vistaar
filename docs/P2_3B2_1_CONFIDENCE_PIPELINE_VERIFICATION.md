# VISTAAR — P2.3B2.1: End-to-End Confidence Pipeline Verification

**Date:** 2026-12-05  
**Scope:** End-to-end verification of confidence assignment, propagation, gating, and explainability across extraction -> normalization -> matching -> validation.

---

## 1. End-to-End Confidence Flow

| Stage | Confidence Source / Value | Status |
|---|---|---|
| Native PDF / Excel Extraction | `0.95` policy default where populated; `None` (unknown) when not set | Preserved as `None` if unknown |
| OCR PDF Extraction | Engine word/line confidence capped at `0.85` | Measured + capped |
| Normalization | Propagates source `confidence` on `TcsSegment`, `StructureEntity`, `BoqItem` | Preserved |
| Entity Matching | `EntityMatch` classification (`exact_match`, `probable_match`, `ambiguous_match`, `unmatched`) | Pairwise match |
| Confidence Gate (`engine.py`) | `apply_confidence_gate(..., threshold=0.80)` runs **before** `confirmed_count` / `unverified_count` | Enforced |
| `ValidationFinding` | `confidence`, `confidence_gate_reason`, `review_label`, `severity_rationale` | Populated |

---

## 2. Gate Placement & Explainability Verification

- `apply_confidence_gate` executes in `backend/validation/engine.py` **before** `confirmed_c` and `unverified_c` are tallied, ensuring below-threshold (`< 0.80`), missing (`None`), and ambiguous-match findings are downgraded to `VerificationStatus.UNVERIFIED`.
- Every `ValidationFinding` carries `review_label="Machine-generated, pending officer review"` and `severity_rationale="Assigned <Severity> per <rule_id> (<rule_name>) v<version>."`.

---

## 3. Exact Test Results

- **Targeted Confidence & Config Tests:** `.venv\Scripts\pytest.exe -q tests/test_finding_confidence_gating.py tests/test_confidence_system.py tests/test_rule_config_loader.py` -> **18 passed in 4.08s**
- **Full Backend Suite:** `.venv\Scripts\pytest.exe -q` -> **129 passed, 1 skipped, 2 warnings in 48.99s** (exit code 0)
