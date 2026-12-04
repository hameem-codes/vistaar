# VISTAAR — P1.2.2: Matching & Zero-Finding Sanity Audit

**Date:** 2026-12-05  
**Target Directory:** `processed_data_full_run/`  
**Validation Run ID:** `val_20261204T183850Z_07015ef5`

---

## 1. Executive Verdict

- **Matching Credibility:** **VERIFIED.** The `305` entries in `matching_report.json` reconcile 1:1 with the `126` unique TCS segments + `179` Plan & Profile structures (`UNIQUE_LEFT = 305`, `TOTAL_LEFT = 305`, zero duplicate counting).
- **Zero-Finding Credibility:** **VERIFIED.** All 9 executed rules (`CH001`, `CH002`, `CH003`, `XD001`, `XD002`, `BQ001`, `BQ002`, `CP001`, `IRC001`) ran their substantive comparison logic over non-empty eligible inputs (e.g., 126 TCS segments, 418 structures, 53 matched structures, 137 BOQ arithmetic items, 345 BOQ duplicate candidates, 37 underpasses). Zero findings means no discrepancies exceeded the currently implemented tolerances.
- **BQ003:** Honestly **skipped** (`No unambiguous BOQ total-length or per-structure-count items mapped to Schedule B/TCS quantities.`).

---

## 2. Matching Input / Output Reconciliation Table

| Source Collection | Input Count | Matching Role | Exact | Probable | Ambiguous | Unmatched | Total |
|---|---|---|---|---|---|---|---|
| `tcs_segments.json` | 126 | `tcs_segment` (TCS Schedule vs Schedule B) | 126 | 0 | 0 | 0 | **126** |
| `structures_plan_profile.json` | 179 | `structure` (left: Plan & Profile -> right: Schedule B) | 17 | 36 | 0 | 126 | **179** |
| `structures_schedule_b.json` | 125 | `structure` (right-hand target pool) | — | — | — | — | *(target)* |
| **Total `matching_report.json`** | **305 left** | **Combined** | **143** | **36** | **0** | **126** | **305** |

---

## 3. Explanation of the 305 Matching Results

- Each entry in `matching_report.json` (`matches`) represents one left-hand entity evaluation: either a `tcs_segment` (`126`) or a Plan & Profile `structure` (`179`), totaling `305`.
- All `126` `unmatched` entries are Plan & Profile `structure` entities with no matching Schedule B candidate within the current `25 m` window / compatibility rules.
- `UNIQUE_LEFT = 305` and `TOTAL_LEFT = 305` confirm no entity is counted more than once.

---

## 4. Reconciliation with Historical Structure Figures

| Metric | Historical Report | Current (`processed_data_full_run/`) | Difference |
|---|---|---|---|
| Plan & Profile structures | 179 | 179 | 0 |
| Schedule B structures | 125 | 125 | 0 |
| Definite matches (`exact` + `probable`) | 58 | 53 (`17` + `36`) | -5 |
| Ambiguous matches | 1 | 0 | -1 |
| Unmatched Plan & Profile | 120 | 126 | +6 |

*Note:* Unmatched Schedule B count (`125 - 53 = 72` vs historical `67`) is not separately emitted in `matching_report.json` because `run_matching` evaluates left-to-right (`pp_unique` -> `sch_b_structs`).

---

## 5. Per-Rule Input & Comparison Counts

| Rule ID | Status | Input Artifact(s) | Eligible / Evaluated Count | Findings |
|---|---|---|---|---|
| `CH001` | `executed` | `tcs_segments.json` | 126 valid TCS segments | 0 |
| `CH002` | `executed` | `tcs_segments.json` | 126 valid TCS segments | 0 |
| `CH003` | `executed` | `pp`, `sa`, `sb`, `summary.json` | 418 total structures (179 + 114 + 125) | 0 |
| `XD001` | `executed` | `matching_report.json`, `pp`, `sb` | 53 matched structures (17 exact + 36 probable) | 0 |
| `XD002` | `executed` | `summary.json`, `tcs_segments.json` | 126 TCS segments vs `56,230 m` design length | 0 |
| `BQ001` | `executed` | `boq_items.json` | 137 BOQ items with qty, rate & amount | 0 |
| `BQ002` | `executed` | `boq_items.json` | 345 BOQ items with rate or amount | 0 |
| `BQ003` | `skipped` | `boq_items.json`, `tcs_segments.json` | 0 unambiguous `km` total-length items | 0 |
| `CP001` | `executed` | `manifest.json`, `tcs_segments.json` | 15 manifest entries + 126 TCS segments | 0 |
| `IRC001` | `executed` | `pp`, `sb` | 37 VUP/LVUP/SVUP structures with `span_length_m` | 0 |

---

## 6. Run Consistency Checks

- `validation_report.json` `run_id` is `val_20261204T183850Z_07015ef5`, `findings: 0`, `executed: 9`, `skipped: 1`.
- `XD001` consumed `processed_data_full_run/normalized/matching_report.json` (verified by `XD001` transitioning from `skipped` in P1.2 to `executed` in P1.2.1).
- Original `processed_data/` and `backups/processed_data_20261204_235500/` remain untouched.
