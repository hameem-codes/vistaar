# VISTAAR — Final Repository Cleanup & Submission Hygiene Manifest

**Date:** 2026-12-05  
**Mode:** Audit & Manifest Only (No files deleted yet; awaiting approval)

---

## 1. Proposed Markdown Classification

### KEEP — Essential Authoritative Documentation
- `README.md`
- `docs/ARCHITECTURE.md`
- `docs/EXTRACTION_AND_NORMALIZATION.md`
- `docs/VALIDATION_RULE_CATALOGUE.md`
- `docs/DEMO_WALKTHROUGH.md`
- `docs/F1A_EXTRACTION_SPIKE_REPORT.md`
- `docs/RESET_6_FINAL_HACKATHON_READINESS_AUDIT.md`
- `docs/RESET_6_3_FINAL_SUBMISSION_VERIFICATION.md`

### CONSOLIDATE / DELETE — Redundant Root & Phase Reports
- **Root-level legacy AI reports & CSVs (25+ files):** `BQ002_DEEP_INVESTIGATION.md`, `BQ002_FIX_REPORT.md`, `EXTRACTION_ERROR_ROOT_CAUSE_REPORT.md`, `FINDINGS_RELIABILITY_AUDIT.md`, `FRONTEND_AUDIT.md`, `FULL_DATASET_REVALIDATION_REPORT.md`, `PHASE_0_*.md`, `VISTAAR_*.md`, `XD001_FLYOVER_INVESTIGATION.md`, and root `*.csv` diagnostic dumps.
- **Intermediate `docs/` phase reports:** `P0_1_*`, `P1_0_*`, `P1_2_2_*`, `P2_0_*`, `P2_1*`, `P2_2*`, `P2_3*`, `RESET_1*` through `RESET_5*`, `RESET_6_1*`, `RESET_6_2*`, `RESET_6_3_1*` (their verified outcomes are already consolidated in `RESET_6_FINAL_HACKATHON_READINESS_AUDIT.md` and `RESET_6_3_FINAL_SUBMISSION_VERIFICATION.md`).

### PRESERVE — Demo & Source Data (Outside GitHub)
- `Datasets/` (read-only NH-753B source DPRs)
- `processed_data_refreshed/` (active refreshed demo dataset)
- `backups/processed_data_20261204_235500/` (P1.1 backup)
- `processed_data/` (original baseline)

---

## 2. Proposed Clutter Deletion Manifest (Safe to Remove)

- `frontend/test-results/` (temporary Playwright screenshots/traces)
- `.pytest_cache/`, `**/__pycache__/` (regenerable Python caches)
- `processed_data_full_run/` (superseded by `processed_data_refreshed/`)

---

## 3. Next Step

Awaiting user approval of this manifest before executing any deletions.
