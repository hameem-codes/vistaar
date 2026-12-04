# VISTAAR — P2.3B2: Confidence Propagation & Finding Explainability Report

**Date:** 2026-12-05  
**Scope:** Verified confidence gating (`apply_confidence_gate`, `0.80` threshold) and added structured finding explainability (`review_label` + `severity_rationale`) on `ValidationFinding`.

---

## 1. Confidence Propagation & Gating

- `compute_finding_confidence` (`backend/validation/models.py`) computes `min(contributing_confidences)` and returns `None` if any contributing confidence is missing.
- `apply_confidence_gate` (`backend/validation/models.py`, invoked in `backend/validation/engine.py`) enforces:
  - Ambiguous entity match -> `VerificationStatus.UNVERIFIED`
  - Missing confidence (`None`) -> `VerificationStatus.UNVERIFIED`
  - Confidence `< 0.80` -> `VerificationStatus.UNVERIFIED`
- **Remaining Limitation:** Native-text PDF/Excel extractors still emit `confidence=None` on some raw records; `apply_confidence_gate` safely routes those to `UNVERIFIED` rather than fabricating `0.95`.

---

## 2. Finding Explainability Schema Changes

- Added `review_label: str = "Machine-generated, pending officer review"` to `ValidationFinding` (`backend/validation/models.py`).
- Added `severity_rationale: str | None = None` to `ValidationFinding`, populated in `ValidationRule.make_finding()` (`backend/validation/base.py`).

---

## 3. Test Results

- **Command:** `.venv\Scripts\pytest.exe -q tests/test_finding_confidence_gating.py tests/test_confidence_system.py tests/test_rule_config_loader.py`
- **Exit Code:** `0`
- **Result:** **18 passed in 4.08s**
