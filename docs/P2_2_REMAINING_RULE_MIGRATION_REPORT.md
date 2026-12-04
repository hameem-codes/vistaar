# VISTAAR — P2.2: Remaining Rule Configuration Migration Report

**Date:** 2026-12-05  
**Scope:** Migrated all remaining 9 validation rules (`CH002–IRC001`) to Rules-as-Data YAML configs while preserving exact existing tolerances, severities, and behavior.

---

## 1. Files Created & Modified

- **Created (9 YAML configs):** `backend/validation/rule_configs/{CH002,CH003,XD001,XD002,BQ001,BQ002,BQ003,CP001,IRC001}.yaml`
- **Modified:**
  - `backend/validation/base.py` (`ValidationRule.build_metadata` & `init_from_config`)
  - `backend/validation/rules/{chainage_rules,cross_doc_rules,boq_rules,completeness_rules,irc_rules}.py`
  - `backend/validation/engine.py` (`build_default_registry()` loads all 10 configs via `load_all_rule_configs()`)
  - `tests/test_rule_config_loader.py` (added `test_all_ten_yaml_configs_load` and updated `test_validation_report_records_all_yaml_config_sources`)

---

## 2. Configuration Summary (All 10 Rules)

All 10 rules (`CH001–IRC001`) now load from `backend/validation/rule_configs/*.yaml` at `version: 1.0.0`, `enabled: true`, and record `config_source="yaml:1.0.0"` plus a 64-char `config_sha256` in `ValidationRunReport.rule_summaries`.

---

## 3. Exact Test Results

- **Command:** `.venv\Scripts\pytest.exe -q`
- **Exit Code:** `0`
- **Result:** **127 passed, 1 skipped, 2 warnings in 34.12s**

---

## 4. PRD Mismatches Deliberately Preserved (for P2.3)

- `Severity` enum (`critical/high/medium/low/info` vs PRD `Critical/Major/Minor/Advisory`).
- `XD001` `1%` relative tolerance & `Critical` escalation; `BQ001` `0.1%` & escalation; `BQ002` fuzzy `>0.95` & `Advisory`; `BQ003` mapping; `CP001` scheduled-structure-drawing scope.
