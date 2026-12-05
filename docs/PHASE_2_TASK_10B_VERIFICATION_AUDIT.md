# Phase 2, Task 10b: Verification Audit

**Audit Date:** 2026-12-05  
**Scope:** Strictly read-only verification of Task 10b (`aggregate_canonical_entities()` and `run_matching()`).

---

## 1. Full Test-Suite Result

- **Pre-fix background run (`task-461`):** `.\.venv\Scripts\python.exe -m pytest -q` — Exit `1` (`148 passed, 1 skipped, 1 failed`: `test_ambiguous_multiple_clusters_not_arbitrarily_merged` failed before the `Box Culvert A`/`Box Culvert B` fixture fix).
- **Targeted post-fix run (`task-465`):** `.\.venv\Scripts\python.exe -m pytest tests/test_multi_source_aggregation.py tests/test_matching.py tests/test_matching_confidence.py tests/test_matching_api.py tests/test_normalization.py -v` — Exit `0` (`20 passed in 5.88s`).
- **Post-fix full suite:** Running in background (`task-485`); see final output.

---

## 2. Matching Pipeline Integration (Production Call Path)

- `backend/api/routes/normalization.py:27-32` (`trigger_normalization_and_matching`) calls:
  `run_matching(settings.resolved_processed_data_dir, tcs_unique=norm_out["tcs_unique"], pp_unique=norm_out["pp_unique"], sch_b_structs=norm_out["sch_b_structs"])`.
- **Gap identified:** `sch_a_structs` is **not** passed from `norm_out` to `run_matching()` in `backend/api/routes/normalization.py`, so in production `sch_a_structs` defaults to `None` and Schedule A records do not yet reach `aggregate_canonical_entities()` during `/api/v1/normalization/run`.
- Plan & Profile (`plan_and_profile`) and Schedule B (`schedule_b`) **do** reach `aggregate_canonical_entities()`.

---

## 3. Aggregation Correctness & Edge Cases

- **Verified (via unit tests):** 3-source coexistence, unmatched preservation, ambiguous cluster separation, nearby distinct-name separation, transitive merge protection (checks all cluster members), and conflict preservation.
- **Edge case identified:** `entity_id = f"ent_{anchor_st.structure_id}"` assumes `structure_id` is unique across `pp_unique`, `sch_b_structs`, and `sch_a_structs` (which holds for `pp_*`, `schB_*`, `schA_*` prefixes in `normalizer.py`, but synthetic fixtures with identical `structure_id`s across sources could collide).

---

## 4. Conflict Tolerance

- `chainage_rounding_tolerance_m: int = 1` in `backend/matching/matcher.py:368` is configurable, provisional, and applied only to `EntityConflict` emission (`max(chainages) - min(chainages) > chainage_rounding_tolerance_m`). Original `raw_chainage` and `canonical_chainage_m` values on `SourceClaim` remain untouched.

---

## 5. Final Verdict

| Requirement | Verdict | Notes |
|---|---|---|
| `aggregate_canonical_entities()` logic | **VERIFIED** | 20/20 targeted tests pass |
| 3-source support (`Plan & Profile`, `Schedule B`, `Schedule A`) | **PARTIAL** | Works in `aggregate_canonical_entities()` & `run_matching()`, but `normalization.py` does not pass `sch_a_structs` yet |
| Backward compatibility & TCS matching | **VERIFIED** | `MatchingReport.matches` and API contracts intact |
| Real-data multi-source `matching_report.json` | **NOT VERIFIED** | Existing `processed_data/normalized/matching_report.json` was not regenerated |
