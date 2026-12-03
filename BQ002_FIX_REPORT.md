# BQ002 Measurement & Presentation False-Positive Fix Report (Phase 7D.5)

## 1. Root Cause
- `Bq002DuplicateBoqItemsRule` in `backend/validation/rules/boq_rules.py` evaluated non-billable measurement rows (numeric height-band descriptions like `1.50` and measurement rows where `rate is None and amount is None`) as well as presentation summary headings (`Structure`, `Sub-Total`).

## 2. Implementation Changes
- Updated `_IGNORED_DESCRIPTIONS` in `backend/validation/rules/boq_rules.py` to include `"sub-total"`, `"subtotal"`, `"structure"`, `"structures"`, `"sl. no."`, and `"s. no."`.
- Added candidate eligibility filtering in `Bq002DuplicateBoqItemsRule.evaluate()` to skip:
  - Ignored/summary descriptions and descriptions shorter than 4 characters.
  - Purely numeric descriptions (`desc_norm.replace(".", "").replace("-", "").isdigit()`).
  - Non-billable measurement/summary rows where both `rate is None` and `amount is None`.
- Preserved the 8-field duplicate identity key `(fname, sec, item_code, desc_norm, unit, item.quantity, item.rate, item.amount)` for genuine billable BOQ duplicates.

## 3. Actual NH-753B Dataset Verification
- **Before (`val_20261203T152252Z_e49b7b13`)**: `37` total findings (`BQ002: 36`, `XD001: 1`).
- **After (`val_20261203T152827Z_71e4f803`)**: **`1` total finding (`XD001: 1`, `BQ002: 0`)**.
- All 36 false-positive `BQ002` findings (30 numeric height-band rows, 4 measurement-only rows without rate/amount, and 2 PPTX summary/heading rows) were eliminated.

## 4. Test Results
- Full `pytest -q` suite: **45 passed, 1 warning in 10.68s**.
