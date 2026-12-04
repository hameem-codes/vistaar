# VISTAAR — P2.3B3.2.1: BQ002 Duplicate BOQ Detection

**Date:** 2026-12-05  
**Scope:** Updated `BQ002.yaml` and `Bq002DuplicateBoqItemsRule` (`backend/validation/rules/boq_rules.py`) to PRD v3 two-tier duplicate detection (`item_code` -> `Major`, description/unit/rate or fuzzy `> 0.95` -> `Advisory`).

---

## 1. Files Modified

- `backend/validation/rule_configs/BQ002.yaml` (`default_severity: Advisory`, `fuzzy_threshold: 0.95`, `item_code_severity: Major`, `min_description_length: 4`)
- `backend/validation/rules/boq_rules.py` (`Bq002DuplicateBoqItemsRule`)

---

## 2. Test Results

- **Command:** `.venv\Scripts\pytest.exe -q tests/test_bq002_regression.py tests/test_rule_config_loader.py`
- **Result:** **15 passed, 1 failed** (`test_bq002_skips_different_item_codes_or_quantities` — `BoqItem` in `normalization/models.py` ignores `item_code` if not declared on `BoqItem`, causing `hb1` and `hb2` to fall into Tier 2).
