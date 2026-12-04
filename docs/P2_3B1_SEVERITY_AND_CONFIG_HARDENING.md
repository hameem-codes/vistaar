# VISTAAR — P2.3B1: PRD Severity Model & Configuration Hardening

**Date:** 2026-12-05  
**Scope:** Implemented canonical PRD v3 `Severity` values (`Critical`, `Major`, `Minor`, `Advisory`) with backward-compatible legacy aliases (`critical`, `high`, `medium`, `low`, `info`), and removed silent Python fallbacks for `CH003`, `BQ002`, `CP001`, and `IRC001`.

---

## 1. Severity Architecture & Legacy Compatibility

- **`backend/validation/models.py` (`Severity`):**
  - Canonical values: `CRITICAL = "Critical"`, `MAJOR = "Major"`, `MINOR = "Minor"`, `ADVISORY = "Advisory"`.
  - Python enum aliases (`HIGH = MAJOR`, `MEDIUM = MINOR`, `LOW = ADVISORY`, `INFO = ADVISORY`) + `_missing_()` case-insensitive deserialization for `critical`, `high`, `medium`, `low`, `info`.
- **`backend/reporting/pdf_report.py` (`_severity_label`):** Updated to recognize both canonical (`major`, `minor`, `advisory`) and legacy (`high`, `medium`, `low`, `info`) strings.

---

## 2. Configuration Hardening

- `CH003`: Requires `tolerance` in `RuleConfig` (no silent `0.0` fallback).
- `BQ002`: Requires `parameters.min_description_length` (no silent `4` fallback).
- `CP001`: Requires non-empty `parameters.expected_dpr_categories` (no silent `_EXPECTED_DPR_CATEGORIES` fallback).
- `IRC001`: Requires non-empty `parameters.min_horizontal_clearance_m` (no silent `_IRC_SP_84_2019_MIN_HORIZONTAL_CLEARANCE_M` fallback); remains `Provisional / Unverified`.

---

## 3. Files Modified

- `backend/validation/models.py`
- `backend/reporting/pdf_report.py`
- `backend/validation/rules/{chainage_rules,boq_rules,completeness_rules,irc_rules}.py`
- `tests/{test_rule_config_loader,test_irc001_regression,test_validation_rules}.py`

---

## 4. Exact Test Results

- **Command:** `.venv\Scripts\pytest.exe -q`
- **Exit Code:** `0`
- **Result:** **129 passed, 1 skipped, 2 warnings in 35.92s**
