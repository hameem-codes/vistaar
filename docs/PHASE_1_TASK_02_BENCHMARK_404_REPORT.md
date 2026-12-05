# Phase 1, Task 02: Benchmark Evidence API 404 Investigation Report

**Date:** 2026-12-05  
**Scope:** Investigate and fix `benchmarks/run_benchmark.py` failing with `404` on `/api/v1/workbench/findings/BQ001_boq_278/evidence`.

---

## 1. Root Cause

- `benchmarks/run_benchmark.py` (`run_performance_benchmark()`) boots `create_app(Settings(demo_mode=True))` and hardcoded:
  `("get_evidence_ms", "GET", "/api/v1/workbench/findings/BQ001_boq_278/evidence")`
- In `demo_mode=True`, the cached demo fixture contains `XD001_ambig_pp_119`, **not** `BQ001_boq_278`.
- Therefore, `GET /api/v1/workbench/findings/BQ001_boq_278/evidence` correctly returned **HTTP 404** because `BQ001_boq_278` does not exist in the cached demo dataset.
- `tests/test_seeded_benchmark.py` passed because it only called `run_seeded_benchmark()` and never executed `run_performance_benchmark()`.

---

## 2. Exact Code Changes

1. **`benchmarks/run_benchmark.py`:** Updated `run_performance_benchmark()` to read the first finding ID dynamically from `GET /api/v1/workbench/findings` (`XD001_ambig_pp_119` in the current demo fixture), assert that at least one finding exists, and benchmark `GET /api/v1/workbench/findings/{first_finding_id}/evidence`.
2. **`tests/test_seeded_benchmark.py`:** Added `test_demo_finding_evidence_retrieval_and_missing_404()` to verify:
   - `GET /api/v1/workbench/findings/{finding_id}/evidence` returns `200` for an existing demo finding.
   - `GET /api/v1/workbench/findings/NON_EXISTENT_FINDING_999/evidence` returns `404`.
3. **`docs/PHASE_1_TASK_02_BENCHMARK_404_REPORT.md`:** This report.

---

## 3. Verification Results

- `.\.venv\Scripts\python.exe benchmarks\run_benchmark.py`: **Exit 0** (`get_evidence_ms: 59.23 ms`, all endpoints `200`).
- `.\.venv\Scripts\python.exe -m pytest tests/test_seeded_benchmark.py -v`: **Exit 0** — `2 passed in 6.19s`.
- `.\.venv\Scripts\python.exe -m pytest -q`: **Exit 0** — `130 passed, 1 skipped, 2 warnings in 36.26s`.
- **Remaining Limitation:** `run_performance_benchmark()` benchmarks the cached demo fixture (`demo_mode=True`) rather than a full live-extracted dataset.
