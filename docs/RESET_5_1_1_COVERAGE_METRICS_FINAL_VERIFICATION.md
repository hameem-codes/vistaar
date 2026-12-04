# VISTAAR — RESET-5.1.1: Coverage Metrics Final Verification

**Date:** 2026-12-05  
**Verdict:** **APPROVED** — `skipped_ambiguous_links` and `skipped_low_confidence_findings` are backward-compatible (`int = 0`), accurately computed in `backend/validation/engine.py`, and verified.

---

## 1. Counter Semantics & Naming Note

- `skipped_ambiguous_links`: Counts `ambiguous_match` entries in `matching_report.matches` (link count, no double-counting).
- `skipped_low_confidence_findings`: Counts findings downgraded to `UNVERIFIED` by `apply_confidence_gate` (`confidence_gate_reason is not None`). *(Naming note: `unverified_low_confidence_findings` would be slightly more precise, but `skipped_low_confidence_findings` is preserved for API stability.)*

---

## 2. Full Regression Results

- **Backend (`.venv\Scripts\pytest.exe -q`):** **129 passed, 1 skipped, 2 warnings in 58.82s** (exit code 0)
- **Frontend (`cd frontend; npx tsc --noEmit`):** **0 errors** (exit code 0)
