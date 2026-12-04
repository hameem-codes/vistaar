# Vistaar — Phase 0 Implementation Sequence

Following the principle **"AI extracts, code validates, the officer decides"**, and given that structured extraction (F1a) is already viable without an LLM, the smallest safe implementation sequence is:

1. **Step 1 — Security & Path Containment Hardening (F1)**
   - Fix `_safe_resolve_file` in `backend/api/routes/inventory.py` to use `target.is_relative_to(base_dir)` instead of `str(target).startswith(str(base_dir))`.
   - Add a unit test in `tests/test_inventory.py` verifying sibling-prefix path traversal is rejected.
2. **Step 2 — Export & Run-ID Consistency (F15/F16)**
   - Regenerate `processed_data/exports/` from the latest `validation_report.json` (`val_20261203T152827Z_71e4f803`) so cached demo exports match the latest validation run ID.
3. **Step 3 — Rule Tolerance & Scope Confirmation (F4/F6/F11)**
   - Confirm with Developer 1 whether `CH001`/`CH002` `0 m` tolerance should remain strict or adopt a configurable tolerance.
   - Confirm whether `BQ003` should remain scoped to unambiguous 1:1 `km` items or expand to additional BOQ-to-schedule mappings.
   - Obtain IRC:SP:84-2019 standard to verify `IRC001` clause number and thresholds.
4. **Step 4 — Optional P2 Scope (F13/F14/F17)**
   - Keep `F13` (CAD/GAD extraction) and `F14` (live LLM observation drafting) deferred unless explicitly requested; no external LLM calls should be introduced.
