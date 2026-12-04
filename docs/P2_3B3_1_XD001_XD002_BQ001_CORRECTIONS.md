# VISTAAR — P2.3B3.1: XD001, XD002 & BQ001 PRD Corrections

**Date:** 2026-12-05  
**Scope:** Aligned `XD001`, `XD002`, and `BQ001` YAML configs and Python rules with PRD v3.

---

## 1. Before / After Policy Changes

| Rule | Before | After (PRD v3) |
|---|---|---|
| `XD001` | `0.05 m` fixed; always `Major` | `max(0.05 m, 1%)`; `Major` default, `Critical` for `Major Bridge`, `Minor Bridge`, `ROB` |
| `XD002` | `max(10.0 m, 0.5%)`; `Major` | `max(10.0 m, 0.5%)`; `Critical` |
| `BQ001` | `max(Rs 1, 0.5%)`; `Major` | `max(Rs 1, 0.1%)`; `Minor` default, `Major` when `diff > Rs 10,000` |

---

## 2. Files Modified

- `backend/validation/rule_configs/{XD001,XD002,BQ001}.yaml`
- `backend/validation/rules/cross_doc_rules.py` (`Xd001StructureDimensionMismatchRule`)
- `backend/validation/rules/boq_rules.py` (`Bq001QuantityRateArithmeticRule`)
- `tests/test_validation_rules.py`

---

## 3. Test Results

- **Command:** `.venv\Scripts\pytest.exe -q tests/test_xd001_matching_regression.py tests/test_validation_rules.py tests/test_bq001_regression.py tests/test_rule_config_loader.py`
- **Exit Code:** `0`
- **Result:** **30 passed in 7.63s**
