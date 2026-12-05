# Phase 2, Task 10d (Stage B): Real-Data Acceptance Report

**Date:** 2026-12-05  
**Scope:** Controlled isolated matching refresh on existing NH-753B normalized data. **Production `processed_data/normalized/matching_report.json` remains untouched.**

---

## 1. Original Report & Backup Verification

- **Original:** `processed_data/normalized/matching_report.json` (`640,527` bytes)
- **Original SHA-256:** `2a1e4fe7789cd1148ae89ea61358038aef72267c8caf3b1dece8d286e1aee484`
- **Backup:** `backups/matching_report_pre_10d_20261205_034400.json` (`640,527` bytes)
- **Backup SHA-256:** `2a1e4fe7789cd1148ae89ea61358038aef72267c8caf3b1dece8d286e1aee484` (exact match)
- **Post-run Original SHA-256:** Verified unchanged (`2a1e4fe7789cd1148ae89ea61358038aef72267c8caf3b1dece8d286e1aee484`).

---

## 2. Execution & Output

- **Isolated Output:** `tmp/vistaar_task_10d/normalized/matching_report.json` (`2,175,134` bytes, `290.04 ms`, exit `0`)
- **Output SHA-256:** `300cc38186c167db5ee0b5db36f0540cf93ffa802a5d6de99896331b4683cd09`

---

## 3. Old vs. New Statistics

| Metric | Old Report | New Isolated Report |
|---|---|---|
| **Pairwise Matches** | `305` (`exact: 149, probable: 35, unmatched: 120, ambiguous: 1`) | `305` (`exact: 149, probable: 36, unmatched: 120, ambiguous: 0`) |
| **Canonical Entities** | `0` | `355` (`355` unique IDs, `0` collisions) |
| **1-Source Entities** | `0` | `296` (`plan_and_profile: 120`, `schedule_a: 110`, `schedule_b: 66`) |
| **2-Source Entities** | `0` | `59` (`plan_and_profile+schedule_b: 59`) |
| **3-Source Entities** | `0` | `0` (Schedule A uses `existing_chainage`; P&P/Schedule B use `design_chainage`) |
| **Conflicts** | `0` | `8` entities (`8` chainage conflicts, `3` dimension conflicts) |

---

## 4. Acceptance Recommendation

- **ACCEPTABLE FOR PRODUCTION REPLACEMENT (pending user approval):** Zero colliding entity IDs, strict `chainage_system` isolation preserved (preventing false 3-source merges between `existing_chainage` and `design_chainage`), `59` two-source entities and `8` unresolved conflicts surfaced cleanly.
- **STOPPED:** Awaiting explicit user approval before replacing `processed_data/normalized/matching_report.json`.
