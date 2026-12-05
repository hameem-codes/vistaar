# Phase 3, Task 13A: Confidence Gate Exception Audit

**Audit Date:** 2026-12-05  
**Scope:** Strictly read-only audit of `confidence=None` handling in `backend/validation/engine.py` and `apply_confidence_gate()`.

---

## 1. Key Audit Answers

1. **Can a production-reachable fact have `confidence=None`?** **Yes (`PRODUCTION_REACHABLE`).** Metadata/uncomputable records in `pdf_extractor.py` and `excel_extractor.py`, as well as legacy `DocumentReference` records, can have `confidence=None`.
2. **Does `engine.py` bypass the gate when `confidence` is missing?** **Yes.** `backend/validation/engine.py:139` checks `if f.confidence is not None and f.verification_status == VerificationStatus.CONFIRMED:`, which skips `apply_confidence_gate()` whenever `f.confidence is None`.
3. **Can a missing-confidence required input create a `CONFIRMED` finding?** **Yes**, if the rule emits `CONFIRMED` with `f.confidence=None`.
4. **Are legacy fixtures used only in tests?** **No** (`PRODUCTION_REACHABLE` for uncomputable extraction paths, though synthetic test fixtures in `test_validation_rules.py` and `test_seeded_benchmark.py` also omit `confidence`).
5. **Is there an explicit exemption mechanism?** **No.**
6. **Smallest safe correction:** Call `apply_confidence_gate(f, contributing_confidences=[f.confidence], threshold=rule_threshold)` for all `CONFIRMED` findings in `engine.py` (removing the `f.confidence is not None` bypass), and supply explicit `confidence=0.95` in synthetic test fixtures that expect `CONFIRMED`.
