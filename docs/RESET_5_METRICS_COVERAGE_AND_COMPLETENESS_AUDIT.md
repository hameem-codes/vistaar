# VISTAAR — RESET-5: Metrics, Coverage & Completeness Audit

**Date:** 2026-12-05  
**Mode:** READ-ONLY AUDIT  

---

## 1. Executive Verdict

- **Rule-Level Execution:** **PASS** (`9/10` rules executed on `processed_data_full_run/`, `1` skipped: `BQ003`).
- **Item-Level & Checked/Skipped Coverage:** **PARTIAL** — `ValidationRunReport` tracks rule-level `executed_rules` / `skipped_rules` and per-rule `findings_count`, `confirmed_count`, `unverified_count`, but does not yet emit a unified `"N facts and M links skipped as unverified or ambiguous"` counter.
- **Portability:** **PASS** — `VISTAAR_PROCESSED_DATA_DIR` and `VISTAAR_DATASETS_DIR` are configurable via `backend/config.py`; `scripts/bootstrap.py` and `backend/reporting/demo.py` support cached demo mode without machine-specific paths.

---

## 2. Rule-Level & Item-Level Coverage (`processed_data_full_run/`)

| Rule ID | Status | Eligible Inputs | Findings |
|---|---|---|---|
| `CH001` | `executed` | 126 valid TCS segments | 0 |
| `CH002` | `executed` | 126 valid TCS segments | 0 |
| `CH003` | `executed` | 418 structures (`179` PP + `114` Sch A + `125` Sch B) | 0 |
| `XD001` | `executed` | 53 matched structures (`17` exact + `36` probable) | 0 |
| `XD002` | `executed` | 126 TCS segments vs `56,230 m` design length | 0 |
| `BQ001` | `executed` | 137 BOQ items with qty, rate & amount | 0 |
| `BQ002` | `executed` | 345 BOQ items with rate or amount | 0 |
| `BQ003` | `skipped` | 0 unambiguous `km` total-length items | 0 |
| `CP001` | `executed` | 15 manifest entries + 126 TCS segments | 0 |
| `IRC001` | `executed` | 37 VUP/LVUP/SVUP structures | 0 |

---

## 3. Honest Metrics for Hackathon Demo

- **Safe:** `15/15` documents ingested, `183,124` raw records extracted, `9/10` rules executed, `BQ003` honestly skipped, `10/10` rules YAML-backed with SHA-256 fingerprints.
- **Do NOT claim:** Do not equate `9/10` rules executed with `90%` item-level coverage, and do not describe `0` findings as proof of `0` real-world discrepancies.
