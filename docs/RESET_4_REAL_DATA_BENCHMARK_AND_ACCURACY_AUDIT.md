# VISTAAR — RESET-4: Real-Data Benchmark & Accuracy Audit

**Date:** 2026-12-05  
**Mode:** READ-ONLY AUDIT  

---

## 1. Executive Verdict

- **Real-Data Execution (`processed_data_full_run/`):** **VERIFIED** (`15/15` documents, `183,124` raw records, `126` TCS, `418` structures, `1,160` BOQ items, `305` matching evaluations, `9` executed rules, `1` skipped rule `BQ003`, `0` findings).
- **Synthetic Seeded Benchmark (`benchmarks/latest_benchmark_results.json`):** **VERIFIED** (`100.0%` evidence coverage, `5.6 ms`).
- **Independently Hand-Labelled Real-Data Accuracy (Precision / Recall / F1):** **NOT MEASURED** — No hand-labelled NH-753B ground truth exists yet.

---

## 2. Honest Claims Suitable for Hackathon Demo

- **Safe to claim:**
  - 15/15 NH-753B documents ingested and 183,124 raw records extracted with 100% `extraction_method` provenance.
  - 10/10 validation rules are YAML-backed with SHA-256 fingerprints, canonical PRD severities, and `0.80` confidence gating.
  - 9/10 rules executed on NH-753B; `BQ003` honestly skipped (`0` unambiguous `km` total-length items); `CP001` missing-drawing deferred pending `F13`.
- **Do NOT claim:**
  - Do not claim extraction accuracy %, precision, or recall on real NH-753B data (not measured).
  - Do not claim zero findings proves zero real-world discrepancies.

---

## 3. Smallest Safe Next Step

- Annotate a stratified sample of **50–100** real NH-753B PDF/Excel items (e.g., 30 Schedule B structures, 30 BOQ rows, 20 TCS segments, 20 Plan & Profile structures) with human ground-truth labels (`raw_value`, `normalized_value`, `unit`, `is_correct`) to measure real-data extraction precision/recall.
