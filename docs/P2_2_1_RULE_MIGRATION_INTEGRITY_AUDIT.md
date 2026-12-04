# VISTAAR — P2.2.1: All-Rules Configuration Migration Integrity Audit

**Date:** 2026-12-05  
**Verdict:** **PASS** — All 10 validation rules (`CH001–IRC001`) are YAML-backed via `backend/validation/rule_configs/*.yaml`, preserve pre-migration behavior, and record `config_source="yaml:1.0.0"` + 64-char `config_sha256` in `ValidationRunReport`.

---

## 1. Ten-Rule Parameter Traceability Table

| Rule ID | YAML File | Meaningful Parameter(s) | YAML Field(s) | Rule Attribute | Remaining Hardcoded Fallback |
|---|---|---|---|---|---|
| `CH001` | `CH001.yaml` | `1.0` m gap tolerance | `tolerance.value` | `self.tolerance_m` | None |
| `CH002` | `CH002.yaml` | `1.0` m overlap tolerance | `tolerance.value` | `self.tolerance_m` | None |
| `CH003` | `CH003.yaml` | `0.0` m limit tolerance | `tolerance.value` | `self.tolerance_m` | None (0.0 if `tolerance` omitted) |
| `XD001` | `XD001.yaml` | `0.05` m span tolerance | `tolerance.value` | `self.tolerance_m` | None |
| `XD002` | `XD002.yaml` | `max(10.0 m, 0.5%)` | `tolerance.value`, `tolerance.relative_pct` | `self.abs_tol_m`, `self.rel_pct` | None |
| `BQ001` | `BQ001.yaml` | `max(1.0, 0.5%)` | `tolerance.value`, `tolerance.relative_pct` | `self.abs_tol`, `self.rel_pct` | None |
| `BQ002` | `BQ002.yaml` | `min_description_length: 4` | `parameters.min_description_length` | `self.min_desc_len` | Default `4` if key omitted |
| `BQ003` | `BQ003.yaml` | `0.05` km tolerance | `tolerance.value` | `self.tolerance_km` | None |
| `CP001` | `CP001.yaml` | 6 expected DPR categories | `parameters.expected_dpr_categories` | `self.expected_categories` | `_EXPECTED_DPR_CATEGORIES` if key omitted |
| `IRC001` | `IRC001.yaml` | `VUP: 20, LVUP: 12, SVUP: 7` | `parameters.min_horizontal_clearance_m` | `self.thresholds` | `_IRC_SP_84_2019_MIN_HORIZONTAL_CLEARANCE_M` if key omitted |

---

## 2. Registry & Reporting Verification

- `load_all_rule_configs()` loads **10** unique rule configs (`CH001–IRC001`) and rejects duplicate `rule_id`s.
- `build_default_registry()` injects all 10 configs in the exact original execution order.
- `ValidationRunReport.rule_summaries` records `config_source="yaml:1.0.0"` and `config_sha256` (64-char hex) for all 10 rules.

---

## 3. Exact Test Results

- **Command:** `.venv\Scripts\pytest.exe -q`
- **Exit Code:** `0`
- **Result:** **127 passed, 1 skipped, 2 warnings in 34.12s**
