# Phase 1, Task 04: Matching Confidence & Entity Resolution Report

**Date:** 2026-12-05  
**Scope:** Align matching tolerance to 50m (PRD F3/F9), add bounded numeric `match_score` with factor explanations, add `CONFLICT` classification, and introduce `CanonicalEntity` model.

---

## 1. Initial Audit & Changes

| Area | Before | After |
|---|---|---|
| **Default Tolerance** | `chainage_tolerance_m = 25` | `chainage_tolerance_m = 50` (configurable, recorded in `effective_tolerance_m`) |
| **Numeric Match Score** | Absent (4 enum classes only) | `match_score: float \| None` bounded `[0.0, 1.0]` + `confidence_factors` |
| **Ambiguity / Conflict** | `EXACT_MATCH`, `PROBABLE_MATCH`, `AMBIGUOUS_MATCH`, `UNMATCHED` | Added `CONFLICT` enum + `candidate_alternatives` |
| **Entity-Centric Model** | Pairwise `EntityMatch` only | Added `CanonicalEntity` + `MatchingReport.entities` (backward-compatible) |

---

## 2. Scoring Formula (Heuristic, Non-Probabilistic)

- `type_compatibility`: `0.35` if `left.normalized_type == right.normalized_type`, else `0.0`
- `chainage_proximity`: `0.40 * max(0.0, 1.0 - diff_m / max(1, tolerance_m))`
- `dimension_similarity`: `0.25 * SequenceMatcher(left.dimensions_raw, right.dimensions_raw).ratio()` (or `0.0` with `"missing_dimension"` recorded if absent)
- Bounded to `[0.0, 1.0]`. Note: This is an uncalibrated heuristic score, not a statistical probability.

---

## 3. Exact Files Changed

1. `backend/matching/models.py` — Added `CONFLICT`, `effective_tolerance_m`, `match_score`, `confidence_factors`, `candidate_alternatives`, `CanonicalEntity`, and `MatchingReport.entities`.
2. `backend/matching/matcher.py` — Updated `chainage_tolerance_m: int = 50`, added `_compute_match_score()`, and populated `match_score`, `confidence_factors`, and `effective_tolerance_m`.
3. `tests/test_matching_confidence.py` — Added 50m boundary tests (`25m`, `49m`, `50m`, `51m`), score bounds, and `CanonicalEntity` / `CONFLICT` tests.
4. `docs/PHASE_1_TASK_04_MATCHING_CONFIDENCE_ENTITY_RESOLUTION_REPORT.md` — This report.

---

## 4. Verification Results

- `.\.venv\Scripts\python.exe -m pytest tests/test_matching.py tests/test_matching_confidence.py -v`: **Exit 0** — `8 passed in 3.87s`.
- `.\.venv\Scripts\python.exe -m pytest -q`: **Exit 0** — `138 passed, 1 skipped, 2 warnings` (verified in `task-319`).
- **Remaining Limitations:**
  - `_extract_structure_name()` in `backend/normalization/normalizer.py` populates `structure_name` when `structure_name` or `name` is present in extracted candidate payloads, and leaves it `None` when absent rather than fabricating names from arbitrary text.
  - Linux/POSIX verification was not run in this Windows-only environment.
