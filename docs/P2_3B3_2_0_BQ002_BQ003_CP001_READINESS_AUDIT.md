# VISTAAR — P2.3B3.2.0: BQ002, BQ003 & CP001 Implementation-Readiness Audit

**Date:** 2026-12-05  
**Scope:** Audit-only readiness assessment of `BQ002`, `BQ003`, and `CP001` against PRD v3 and `processed_data_full_run/normalized/`. No code or YAML configs were modified.

---

## 1. Executive Summary & Classifications

| Rule ID | Classification | Summary |
|---|---|---|
| `BQ002` | **NON-COMPLIANT** | Needs `item_code` duplicate tier (`Major`), fuzzy description `> 0.95` (`difflib.SequenceMatcher`) + description/unit/rate-only tier (`Advisory`). |
| `BQ003` | **NON-COMPLIANT** | Needs `max(1%, unit_min)` tolerance and `Major` severity; must preserve honest `skipped` behavior when `km_total == 0`. |
| `CP001` | **NON-COMPLIANT** | Needs `Advisory` severity; `F13` drawing extraction is deferred, so `CP001` should flag missing DPR categories / unmatched Schedule B structures as `Advisory` without claiming CAD drawings were parsed. |

---

## 2. Measured Dataset Coverage (`processed_data_full_run/normalized/boq_items.json`)

- **Total BOQ items:** `1,160`
- **Items with `item_code`:** `0` (`0%`)
- **Items with `quantity`:** `832` (`71.7%`)
- **Items with `unit`:** `968` (`83.4%`)
- **Unambiguous `km` total-length BOQ items:** `0` (`BQ003` skips honestly)

---

## 3. Recommended Minimal Implementation (P2.3B3.2.1)

1. **`BQ002`:**
   - `BQ002.yaml`: `default_severity: Advisory`, `parameters: {min_description_length: 4, fuzzy_threshold: 0.95, item_code_severity: Major}`.
   - `Bq002DuplicateBoqItemsRule`: Group exact `item_code` duplicates within same document/sheet -> `Major`; group description/unit/rate or fuzzy `> 0.95` (`SequenceMatcher`) -> `Advisory` (`UNVERIFIED`).
2. **`BQ003`:**
   - `BQ003.yaml`: `default_severity: Major`, `tolerance: {value: 0.05, unit: km, mode: max_of, relative_pct: 1.0}`.
   - `Bq003BoqVsScheduleQuantityRule`: Use `max(self.unit_min, self.rel_pct * tcs_km)` and `Major` severity; preserve honest `skipped` when no unambiguous mapping exists.
3. **`CP001`:**
   - `CP001.yaml`: `default_severity: Advisory`.
   - `Cp001MissingScheduleDrawingRefsRule`: Emit `Advisory` findings.

---

## 4. Test Results

- **Command:** `.venv\Scripts\pytest.exe -q tests/test_bq002_regression.py tests/test_validation_rules.py`
- **Exit Code:** `0`
- **Result:** **11 passed in 5.57s**
