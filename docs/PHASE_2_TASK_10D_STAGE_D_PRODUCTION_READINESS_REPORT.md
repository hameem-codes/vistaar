# Phase 2, Task 10d (Stage D): Production Refresh Readiness Report

**Audit Date:** 2026-12-05  
**Decision:** **READY FOR EXPLICIT APPROVAL**  
**Scope:** Strictly read-only readiness audit. Production `processed_data/normalized/matching_report.json` was **not** modified.

---

## 1. File Integrity & SHA-256 Hashes

| Artifact | Size (bytes) | SHA-256 |
|---|---|---|
| `processed_data/normalized/matching_report.json` | `640,527` | `2a1e4fe7789cd1148ae89ea61358038aef72267c8caf3b1dece8d286e1aee484` |
| `backups/matching_report_pre_10d_20261205_034400.json` | `640,527` | `2a1e4fe7789cd1148ae89ea61358038aef72267c8caf3b1dece8d286e1aee484` |
| `tmp/vistaar_task_10d_fix/normalized/matching_report.json` | `2,174,423` | `293ebb626bd3c36780884a883b0133022fdf3be3666fa99d93e7f245c1597d1a` |

---

## 2. Entity, Claim & Culvert-Pair Integrity

- **Pairwise Matches:** `305` (`exact_match: 149`, `probable_match: 36`, `unmatched: 120`)
- **Canonical Entities:** `359` (`359` unique IDs, `0` collisions, `0` duplicate source-category violations)
- **Total Source Claims:** `418` (`179` Plan & Profile + `114` Schedule A + `125` Schedule B)
- **All 4 Schedule A Culvert Pairs (`r7/r8`, `r29/r30`, `r35/r36`, `r17/r18`):** Verified in **8 separate** `CanonicalEntity` records.

---

## 3. Remaining Conflicts (4 Entities, All Unresolved)

1. `ent_plan_and_profile_pp_70`: `chainage` (`5.0 m`, `unresolved`) — `136+305` vs `136+310`
2. `ent_plan_and_profile_pp_92`: `chainage` (`5.0 m`, `unresolved`) — `140+305` vs `140+310`
3. `ent_plan_and_profile_pp_116`: `chainage` (`20.0 m`, `unresolved`) — `148+370` vs `148+350`
4. `ent_plan_and_profile_pp_119`: `chainage` (`10.0 m`, `unresolved`) + `dimensions` (`unresolved`) — `148+990` (`4X35+8X30m`) vs `149+000` (`4x30 + 4x35 + 4x30`)

---

## 4. API Compatibility & Proposed Replacement Procedure

- **API Compatibility:** `MatchingReport.model_validate_json()` succeeds; `GET /api/v1/matching/entities` and `/ambiguous` serialize `claims`, `conflicts`, `overall_status`, and `alternative_candidates` cleanly.
- **Proposed Replacement (DO NOT EXECUTE WITHOUT EXPLICIT APPROVAL):**
  1. Verify backup `backups/matching_report_pre_10d_20261205_034400.json` SHA-256 == `2a1e4fe7789cd1148ae89ea61358038aef72267c8caf3b1dece8d286e1aee484`.
  2. Copy `tmp/vistaar_task_10d_fix/normalized/matching_report.json` → `processed_data/normalized/matching_report.json`.
  3. Verify destination SHA-256 == `293ebb626bd3c36780884a883b0133022fdf3be3666fa99d93e7f245c1597d1a`.
  4. **Rollback:** Restore `backups/matching_report_pre_10d_20261205_034400.json` → `processed_data/normalized/matching_report.json`.
