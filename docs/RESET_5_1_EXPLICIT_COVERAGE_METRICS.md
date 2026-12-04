# VISTAAR — RESET-5.1: Explicit Validation Coverage Metrics

**Date:** 2026-12-05  
**Scope:** Added `skipped_ambiguous_links` and `skipped_low_confidence_findings` to `ValidationRunReport` (`backend/validation/models.py`, `backend/validation/engine.py`).

---

## 1. New Coverage Fields

- `ValidationRunReport.skipped_ambiguous_links: int = 0` — count of `ambiguous_match` entries in `matching_report.matches`.
- `ValidationRunReport.skipped_low_confidence_findings: int = 0` — count of findings downgraded by `apply_confidence_gate` (`confidence_gate_reason is not None`).

---

## 2. Files Changed & Test Results

- `backend/validation/models.py`, `backend/validation/engine.py`, `tests/test_rule_config_loader.py`
- **Command:** `.venv\Scripts\pytest.exe -q tests/test_rule_config_loader.py tests/test_validation_rules.py tests/test_finding_confidence_gating.py` -> **24 passed** (exit code 0).
