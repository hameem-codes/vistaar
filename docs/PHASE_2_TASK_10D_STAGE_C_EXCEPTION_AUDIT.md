# Phase 2, Task 10d (Stage C): Real-Data Exceptions & Matching Quality Audit

**Audit Date:** 2026-12-05  
**Scope:** Strictly read-only audit of `tmp/vistaar_task_10d/normalized/matching_report.json`.

---

## 1. The 4 "Missing" Schedule A Records (Resolved: 0 Lost)

- **Input:** `114` Schedule A records. **Output:** `114` Schedule A `SourceClaim`s across `110` entities.
- **Reason:** **4 pairs of nearby culverts within Schedule A** fell within `50 m` of each other (with no `structure_name`) and were intra-source merged into 4 entities (all 4 flagged with `chainage` conflicts):
  1. `ent_schedule_a_schA_501a5eb1e6138a70_p8_t1_r7`: `124+280` (`1x0.9`) + `124+330` (`1x1.2`)
  2. `ent_schedule_a_schA_501a5eb1e6138a70_p8_t1_r29`: `136+440` (`1x0.9`) + `136+470` (`1x0.9`)
  3. `ent_schedule_a_schA_501a5eb1e6138a70_p8_t1_r35`: `138+300` (`1x0.9`) + `138+350` (`1x0.9`)
  4. `ent_schedule_a_schA_501a5eb1e6138a70_p9_t1_r17`: `148+900` (`3x1.2`) + `148+930` (`1x0.9`)
- **Total Reconciliation:** `179 (P&P) + 114 (Sch A) + 125 (Sch B) = 418` input records = **`418` `SourceClaim`s** (0 lost).

---

## 2. Chainage-System Isolation

- Schedule A uses `existing_chainage`; Plan & Profile and Schedule B use `design_chainage`.
- **Recommendation:** Strict `chainage_system` isolation is **correct** and must NOT be relaxed without a verified project chainage-equation table.

---

## 3. Changed Ambiguous Classification (`match_st_pp_119`)

- **Old:** `match_st_pp_119` (`FLYOVER @ 148+990 (4X35+8X30m)`) was `ambiguous_match` (`Span dimensions conflict with nearby candidate(s)`).
- **New:** `match_st_pp_119` is `probable_match` (`diff = 10 m`, `match_score = 0.6943`), while `ent_plan_and_profile_pp_119` is flagged as `conflict` (`chainage: 10.0 m`, `dimensions`).

---

## 4. All 8 Conflict Entities (3 Dimension Conflicts Overlap)

1. `ent_plan_and_profile_pp_70`: `chainage` (`5.0 m`) — `136+305` vs `136+310`
2. `ent_plan_and_profile_pp_92`: `chainage` (`5.0 m`) — `140+305` vs `140+310`
3. `ent_plan_and_profile_pp_116`: `chainage` (`20.0 m`) — `148+370` vs `148+350`
4. `ent_plan_and_profile_pp_119`: `chainage` (`10.0 m`) + `dimensions` — `148+990` (`4X35+8X30m`) vs `149+000` (`4x30 + 4x35 + 4x30`)
5. `ent_schedule_a_schA_501a5eb1e6138a70_p8_t1_r7`: `chainage` (`50.0 m`) + `dimensions`
6. `ent_schedule_a_schA_501a5eb1e6138a70_p8_t1_r29`: `chainage` (`30.0 m`)
7. `ent_schedule_a_schA_501a5eb1e6138a70_p8_t1_r35`: `chainage` (`50.0 m`)
8. `ent_schedule_a_schA_501a5eb1e6138a70_p9_t1_r17`: `chainage` (`30.0 m`) + `dimensions`

---

## 5. Final Recommendation

- **ACCEPTABLE AFTER SPECIFIC FIXES:** Prevent intra-source merging within the same `source_category` in `aggregate_canonical_entities()` (so two distinct culverts in Schedule A within `50 m` are never merged with each other).
- **Production `processed_data/normalized/matching_report.json` remains untouched.**
