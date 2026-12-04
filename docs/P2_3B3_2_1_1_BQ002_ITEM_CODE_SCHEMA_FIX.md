# VISTAAR — P2.3B3.2.1.1: BQ002 Item-Code Schema Correction

**Date:** 2026-12-05  
**Root Cause:** `BoqItem` (`backend/normalization/models.py`) did not declare `item_code`, causing Pydantic to silently drop `item_code` during construction/deserialization so `hb1` (`"3.01a"`) and `hb2` (`"3.01b"`) fell into Tier 2.

---

## 1. Fix Applied

- **`backend/normalization/models.py` (`BoqItem`):** Added `item_code: str | None = None` (optional, backward-compatible).
- **Dataset Limitation:** In `processed_data_full_run/normalized/boq_items.json` (`1,160` items), `item_code` is `None` on all records, so Tier 1 (`item_code` -> `Major`) is verified via unit/regression tests rather than live NH-753B data.

---

## 2. Test Results

- **Command:** `.venv\Scripts\pytest.exe -q tests/test_bq002_regression.py tests/test_rule_config_loader.py tests/test_normalization.py`
- **Exit Code:** `0`
- **Result:** **20 passed in 3.76s**
