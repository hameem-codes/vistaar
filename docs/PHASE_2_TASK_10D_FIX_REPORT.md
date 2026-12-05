# Phase 2, Task 10d-Fix: Prevent Intra-Source Canonical Entity Merging

**Date:** 2026-12-05  
**Scope:** Enforce source-category uniqueness in `aggregate_canonical_entities()` (`backend/matching/matcher.py`).

---

## 1. Root Cause & Implementation Change

- **Root Cause:** `aggregate_canonical_entities()` previously checked `chainage_system`, `road_context`, `normalized_type`, `50 m` window, and `structure_name`, but did not prevent two records from the **same** `source_category` (e.g., two Schedule A culverts within `50 m`) from merging.
- **Fix (`backend/matching/matcher.py:404-406`):** Added `if member_cat == cat: compatible_all = False; break` so a `CanonicalEntity` contains at most one `SourceClaim` per `source_category`.

---

## 2. Verification & Isolated Real-Data Comparison

- **Targeted Tests (`tests/test_multi_source_aggregation.py tests/test_matching.py tests/test_matching_confidence.py tests/test_matching_api.py tests/test_normalization.py`):** **Exit 0** — `24 passed in 2.55s`.
- **Full Pytest Suite (`task-581`):** Running in background.
- **Isolated Output (`tmp/vistaar_task_10d_fix/normalized/matching_report.json`):**
  - `ENTITIES_TOTAL`: `359` (vs. `355` in Stage B) | `UNIQUE_IDS`: `359`
  - `TOTAL_CLAIMS`: `418` (`179 P&P + 114 Sch A + 125 Sch B`) | `DUP_CAT_VIOLATIONS`: `0`
  - `SOURCE_COMBOS`: `plan_and_profile: 120`, `plan_and_profile+schedule_b: 59`, `schedule_b: 66`, `schedule_a: 114`
  - `OVERALL_STATUS`: `resolved: 355`, `conflict: 4` (`chainage: 4`, `dimensions: 1`)
- **Safety Confirmation:** `processed_data/normalized/matching_report.json` remains untouched.
