# VISTAAR — P2.1: Rule Configuration Foundation + CH001 Migration Report

**Date:** 2026-12-05  
**Scope:** Implemented strict Pydantic v2 YAML rule configuration foundation (`F10`) and migrated `CH001` (`Ch001ChainageGapsRule`) without changing its existing validation behavior.

---

## 1. Files Created & Modified

- **Created:**
  - `backend/validation/config_loader.py` (`RuleConfig`, `ToleranceConfig`, `ClauseCitationConfig`, `ApprovalConfig`, `RuleConfigError`, `load_rule_config_file`, `load_all_rule_configs`, `load_rule_config`)
  - `backend/validation/rule_configs/CH001.yaml`
  - `tests/test_rule_config_loader.py`
- **Modified:**
  - `backend/validation/rules/chainage_rules.py` (`Ch001ChainageGapsRule` now reads `tolerance_m`, `metadata`, `enabled`, and `suggested_action` from `RuleConfig`)
  - `backend/validation/models.py` (added `config_source: str = "python_metadata"` to `RuleExecutionSummary`)
  - `backend/validation/engine.py` (`build_default_registry()` injects `load_rule_config("CH001")`; `run_validation_engine()` records `yaml:<version>` vs `python_metadata`)

---

## 2. Schema & Loader Behavior

- `RuleConfig` uses `ConfigDict(extra="forbid")`, regex-validates `rule_id` (`^[A-Z]{2,5}\d{3}$`) and `version` (`^\d+\.\d+\.\d+$`), validates `default_severity` against `Severity`, `tolerance` (`value >= 0`, `unit`, `mode`), and `min_input_confidence` (`0.0 <= x <= 1.0`).
- `load_rule_config` / `load_all_rule_configs` use `yaml.safe_load`, reject missing files, malformed YAML, unknown fields, and duplicate `rule_id`s with `RuleConfigError`.

---

## 3. CH001 Migration & Version Tracking

- `CH001.yaml` encodes `tolerance: {value: 1.0, unit: m, mode: absolute}`, `default_severity: high`, `version: 1.0.0`, `enabled: true`.
- `RuleExecutionSummary.config_source` records `"yaml:1.0.0"` for `CH001` and `"python_metadata"` for `CH002–IRC001`.
- **Limitation:** Only the config version (`yaml:1.0.0`) is recorded in `RuleExecutionSummary`; full YAML content hashing/snapshotting can be added in P2.2 if needed.

---

## 4. Test Results

- **Command:** `.venv\Scripts\pytest.exe -q tests/test_rule_config_loader.py tests/test_validation_rules.py`
- **Result:** **16 passed in 3.97s** (exit code 0).

---

## 5. Next Steps (P2.2)

- Migrate `CH002–IRC001` to `backend/validation/rule_configs/*.yaml` and align `Severity` enum (`Critical`, `Major`, `Minor`, `Advisory`) per PRD v3.
