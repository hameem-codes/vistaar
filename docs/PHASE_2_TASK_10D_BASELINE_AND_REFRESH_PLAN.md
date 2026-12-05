# Phase 2, Task 10d (Stage A): Baseline Inspection & Refresh Plan

**Date:** 2026-12-05  
**Scope:** Stage A read-only baseline inspection. **No matching refresh has been executed.**

---

## 1. Repository Baseline

- **Branch & Commit:** `main...origin/main` @ `23f2376` (with uncommitted Tasks 01–10c changes preserved).
- **Existing Backups:** `backups/processed_data_20261204_235500/`

---

## 2. Existing Normalized Data Inventory (`processed_data/normalized/`)

- `tcs_segments.json`: **126** records
- `structures_plan_profile.json`: **179** records
- `structures_schedule_a.json`: **114** records
- `structures_schedule_b.json`: **125** records
- `boq_items.json`: present (excluded from Phase 2 structure aggregation; reserved for Phase 3 `BQ003`).

---

## 3. Existing `matching_report.json` Statistics

- **Path:** `processed_data/normalized/matching_report.json`
- **Size:** `640,527` bytes
- **SHA-256:** `2a1e4fe7789cd1148ae89ea61358038aef72267c8caf3b1dece8d286e1aee484`
- **Pairwise Matches:** `305` (`ambiguous_match: 1`, `exact_match: 149`, `probable_match: 35`, `unmatched: 120`)
- **Canonical Entities (`entities`):** `0` (legacy format prior to Task 10b)

---

## 4. Production Call-Path Evidence

- `backend/api/routes/normalization.py:27-33` (`trigger_normalization_and_matching`) passes `tcs_unique`, `pp_unique`, `sch_b_structs`, and `sch_a_structs` to `run_matching()`.
- `backend/matching/matcher.py:523` (`run_matching`) forwards `pp_unique`, `sch_b_structs`, and `sch_a_structs` to `aggregate_canonical_entities()`.

---

## 5. Proposed Backup, Refresh & Rollback Procedure (Stage B — Awaiting Approval)

1. **Backup:** Copy `processed_data/normalized/matching_report.json` to `backups/matching_report_pre_10d_<timestamp>.json` and verify SHA-256 matches `2a1e4fe7789cd1148ae89ea61358038aef72267c8caf3b1dece8d286e1aee484`.
2. **Isolated Refresh:** Run `run_matching()` writing to a temporary directory (`tmp_path / "normalized" / "matching_report.json"`) using the existing normalized JSON files only (no extraction, no validation).
3. **Compare & Accept:** Compare old vs. new statistics (source coverage, 1/2/3-source entity counts, conflicts, ambiguities, no colliding IDs). Only replace `processed_data/normalized/matching_report.json` after explicit user approval.
4. **Rollback:** Restore `backups/matching_report_pre_10d_<timestamp>.json` to `processed_data/normalized/matching_report.json`.
