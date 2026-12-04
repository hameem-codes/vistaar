# VISTAAR — P2.3B3.2.1.2: BQ002 Final Regression & Dataset Verification

**Date:** 2026-12-05  
**Verdict:** **PASS** — `BQ002` two-tier duplicate detection (`item_code` -> `Major`, description/unit/rate or fuzzy `> 0.95` -> `Advisory`) and `BoqItem.item_code` schema propagation verified.

---

## 1. Dataset Verification (`processed_data_full_run/normalized/boq_items.json`)

- **Total BOQ items:** `1,160`
- **Records with `item_code`:** `0` (Tier 1 exact-code duplicate detection is verified on synthetic/regression tests; real NH-753B BOQ items lack `item_code`).
- **Confirmed findings:** `0` | **Unverified findings:** `0`

---

## 2. Full Backend Test Results

- **Command:** `.venv\Scripts\pytest.exe -q`
- **Result:** **129 passed, 1 skipped, 2 warnings in 47.02s** (exit code 0)
