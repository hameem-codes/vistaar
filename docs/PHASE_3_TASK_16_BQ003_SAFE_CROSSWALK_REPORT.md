# Phase 3, Task 16: BQ003 Safe Crosswalk & Skipped-Check Evidence Report

**Date:** 2026-12-05  
**Scope:** Strengthen `Bq003BoqVsScheduleQuantityRule` (`backend/validation/rules/boq_rules.py`) to reject ambiguous multi-candidate mappings and preserve explicit skipped-check reasons.

---

## 1. Exact Files Changed

1. `backend/validation/rules/boq_rules.py` — Added ambiguous-candidate guard (`len(km_items) > 1` → `status="skipped"` with competing `boq_id`s) and explicit RECAP/lump-sum exclusion reason.
2. `tests/test_bq003_safe_crosswalk.py` — Added tests for reliable crosswalk (`Major` + `CONFIRMED`), ambiguous mapping skip, and RECAP/lump-sum skip.
3. `docs/PHASE_3_TASK_16_BQ003_SAFE_CROSSWALK_REPORT.md` — This report.

---

## 2. Verification Results

- `.\.venv\Scripts\python.exe -m pytest tests/test_bq003_safe_crosswalk.py tests/test_validation_rules.py -v`: **Exit 0** — `10 passed`.
- `.\.venv\Scripts\python.exe -m pytest -q` (`task-931`): Running in background.
- **Safety Confirmation:** No source DPRs, `processed_data/`, or backups were modified.
