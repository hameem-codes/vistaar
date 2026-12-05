# Phase 2, Task 10b: Multi-Source Canonical Entity Aggregation Report

**Date:** 2026-12-05  
**Scope:** Implement `aggregate_canonical_entities()` supporting Plan & Profile, Schedule B, and Schedule A, and wire it into `run_matching()`.

---

## 1. Files Inspected & Changed

- **Changed:**
  1. `backend/matching/matcher.py` — Added `_to_source_claim()`, `aggregate_canonical_entities()`, and optional `sch_a_structs` parameter in `run_matching()`.
  2. `tests/test_multi_source_aggregation.py` — Added 4 tests covering 3-source aggregation, deterministic IDs, nearby distinct names, chainage/dimension conflicts, and ambiguous clusters.
  3. `docs/PHASE_2_TASK_10B_MULTI_SOURCE_AGGREGATION_REPORT.md` — This report.

---

## 2. Aggregation & Conflict Logic

- **Source Categories:** `plan_and_profile`, `schedule_b`, `schedule_a`.
- **Stable IDs:** `ent_{anchor.structure_id}` (deterministic from anchor `structure_id`).
- **Transitive Merge Protection:** Each candidate is checked against **all** existing members of a cluster for `chainage_system`, `road_context`, `normalized_type`, `50 m` window, and compatible `structure_name`.
- **Conflicts:** Preserves all `SourceClaim`s and emits `EntityConflict` (`status="unresolved"`) for chainage differences exceeding `chainage_rounding_tolerance_m` (`1 m`, configurable) and comparable span dimension differences.
- **Ambiguity:** Multiple qualifying clusters produce a standalone `CanonicalEntity` with `overall_status="ambiguous"` and `alternative_candidates`.

---

## 3. Verification Results

- `.\.venv\Scripts\python.exe -m pytest tests/test_multi_source_aggregation.py tests/test_matching.py tests/test_matching_confidence.py tests/test_matching_api.py tests/test_normalization.py -v`: **Exit 0** — `19 passed`.
- `.\.venv\Scripts\python.exe -m pytest -q`: Running in background (`task-476`).
- **Remaining Limitations:** `processed_data/normalized/matching_report.json` was not regenerated; BOQ-to-structure mapping (Phase 3 `BQ003`) and Drawing/GAD extraction (P2) remain out of scope.
