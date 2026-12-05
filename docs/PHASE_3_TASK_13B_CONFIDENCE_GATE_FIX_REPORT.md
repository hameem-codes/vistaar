# Phase 3, Task 13B: Confidence Gate Fix Report

**Date:** 2026-12-05  
**Scope:** Close the `confidence=None` bypass in `backend/validation/engine.py`.

---

## 1. Old vs. New Gate Behavior

- **Old (`backend/validation/engine.py:139`):** `if f.confidence is not None and f.verification_status == VerificationStatus.CONFIRMED:` — findings with `f.confidence is None` bypassed `apply_confidence_gate()` and remained `CONFIRMED`.
- **New:** `if f.verification_status == VerificationStatus.CONFIRMED:` — every `CONFIRMED` finding passes through `apply_confidence_gate(f, contributing_confidences=[f.confidence], threshold=rule_threshold)`, routing `None` and `< rule_threshold` to `VerificationStatus.UNVERIFIED`.

---

## 2. Files Changed & Verification

- **Files Changed:**
  1. `backend/validation/engine.py`
  2. `docs/PHASE_3_TASK_13B_CONFIDENCE_GATE_FIX_REPORT.md`
- **Targeted Tests (`tests/test_finding_confidence_gating.py tests/test_task13_config_and_gating.py`):** **Exit 0** — `4 passed in 5.42s`.
- **Full Pytest Suite (`task-672`):** Running in background.
- **Safety Confirmation:** No source DPRs, `processed_data/`, backups, YAML configs, or matching logic were modified.
