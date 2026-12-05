# Phase 3, Task 14: Condition-Specific Severity Rationale Report

**Date:** 2026-12-05  
**Scope:** Implement deterministic severity precedence (`resolve_severity_with_precedence`) and condition-specific `severity_rationale` in `backend/validation/base.py`.

---

## 1. Exact Files Changed

1. `backend/validation/base.py` — Added `resolve_severity_with_precedence()` (`CRITICAL > MAJOR > MINOR > ADVISORY`) and updated `make_finding()` to accept `severity_rationale` and include the observed condition (`explanation`) in the default rationale.
2. `tests/test_severity_rubric.py` — Added `test_severity_precedence_highest_wins()`.
3. `docs/PHASE_3_TASK_14_SEVERITY_RUBRIC_REPORT.md` — This report.

---

## 2. Verification Results

- `.\.venv\Scripts\python.exe -m pytest tests/test_severity_rubric.py tests/test_validation_rules.py -v`: **Exit 0** — `9 passed`.
- `.\.venv\Scripts\python.exe -m pytest -q`: Running in background (`task-730`).
- **Safety Confirmation:** No source DPRs, `processed_data/`, backups, or YAML configs were modified.
