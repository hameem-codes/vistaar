# VISTAAR — P2.0: Rules-as-Data Architecture Audit

**Date:** 2026-12-05  
**Scope:** Inspection-only architecture audit and implementation plan for **F10 (Rules-as-Data)**. No application code, rules, or dependencies were modified.

---

## 1. Executive Summary

- **Current State:** All 10 validation rules (`CH001–IRC001`) are Python subclasses of `ValidationRule` (`backend/validation/base.py`) with hardcoded tolerances, severities, and `RuleMetadata` (`backend/validation/models.py`). No YAML/JSON rule configuration files exist.
- **Recommended Design:** Keep deterministic comparison logic in Python `ValidationRule` subclasses, and externalize rule metadata, tolerances, severities, escalation thresholds, clause citations, `enabled` state, and approval metadata into **Pydantic-validated YAML files** (`backend/validation/rule_configs/*.yaml`). `PyYAML 6.0.2` is already installed in `.venv`.
- **Best First Rule to Migrate:** **`CH001`** (`Ch001ChainageGapsRule`) — single-parameter (`tolerance_m: 1.0`), no escalation tiers, no cross-document dependencies, and covered by `tests/test_validation_rules.py`.

---

## 2. Existing Architecture Map

- **`backend/validation/models.py`:** `Severity` (`critical`, `high`, `medium`, `low`, `info`), `VerificationStatus`, `OfficerDecision`, `RuleMetadata`, `ValidationFinding`, `RuleExecutionSummary`, `ValidationRunReport`.
- **`backend/validation/base.py`:** `ValidationContext`, `RuleExecutionResult`, `ValidationRule` (abstract base with `metadata: RuleMetadata` and `make_finding(...)`).
- **`backend/validation/registry.py`:** `RuleRegistry` storing ordered `ValidationRule` instances.
- **`backend/validation/engine.py`:** `build_default_registry()` instantiates all 10 rules; `run_validation_engine(...)` loads normalized artifacts + `matching_report.json` and runs each rule.
- **`backend/validation/rules/`:** `chainage_rules.py`, `cross_doc_rules.py`, `boq_rules.py`, `completeness_rules.py`, `irc_rules.py`.

---

## 3. Ten-Rule Inspection Table

| Rule ID | Description | Parameters / Tolerance | Current Severity | Clause | Dependencies | Tests | Migration Risk |
|---|---|---|---|---|---|---|---|
| `CH001` | Chainage gaps | `_CHAINAGE_TOLERANCE_M = 1` (hardcoded) | `HIGH` | None | `tcs_segments` | `test_validation_rules.py` | **Low** |
| `CH002` | Chainage overlaps | `_CHAINAGE_TOLERANCE_M = 1` (hardcoded) | `HIGH` | None | `tcs_segments` | `test_validation_rules.py` | **Low** |
| `CH003` | Structures outside limits | `0 m` (hardcoded `< low` / `> high`) | `HIGH` | None | `normalization_summary`, `pp/sa/sb` | `test_validation_rules.py` | **Low** |
| `XD001` | Structure span mismatch | `>= 0.05 m` fixed (no `1%` term) | `HIGH` | None | `matching_report`, `pp`, `sb` | `test_xd001_matching_regression.py` | **Medium** |
| `XD002` | Project length mismatch | `max(10.0, design_length_m * 0.005)` | `HIGH` | None | `normalization_summary`, `tcs_segments` | `test_validation_rules.py` | **Low** |
| `BQ001` | Qty × Rate arithmetic | `max(1.0, 0.005 * expected)` (0.5%) | `HIGH` | None | `boq_items` | `test_bq001_regression.py` | **Medium** |
| `BQ002` | Duplicate BOQ items | Exact normalized tuple | `MEDIUM` | None | `boq_items` | `test_bq002_regression.py` | **Medium** |
| `BQ003` | BOQ vs Schedule qty | `abs(qty - tcs_km) > 0.05` | `MEDIUM` | None | `boq_items`, `sb`, `tcs_segments` | `test_validation_rules.py` | **Medium** (currently skipped) |
| `CP001` | Completeness checks | `_EXPECTED_DPR_CATEGORIES` | `MEDIUM` | None | `document_manifest`, `tcs_segments` | `test_validation_rules.py` | **Low** |
| `IRC001` | Underpass clearance | `VUP: 20, LVUP: 12, SVUP: 7` | `HIGH` | `IRC:SP:84-2019` (unverified) | `pp`, `sb` | `test_irc001_regression.py` | **Low** (must stay provisional) |

---

## 4. F10 Requirement Gap Analysis

- **Exists:** `RuleMetadata` with `rule_id`, `rule_name`, `description`, `severity`, `required_inputs`, `applicable_scope`, `evidence_requirements`, `rule_version`, `standard_reference`, `clause_number`, `standards_verification_status`.
- **Missing:**
  1. External YAML/JSON rule files.
  2. Schema validation on load (rejecting malformed/unsupported configs).
  3. Configurable `tolerance` (`value`, `unit`, `mode`: `absolute`/`relative`/`max_of`), `min_input_confidence`, `enabled` flag, `severity_escalation`, and `approval` metadata (`approved_by`, `effective_date`).
  4. Separation of rule config from Python comparison logic.

---

## 5. Recommended Configuration Schema & Directory Structure

- **Format:** YAML (`PyYAML 6.0.2` already installed) validated by a strict Pydantic v2 `RuleConfig` model (`extra="forbid"`).
- **Proposed Directory:**
  - `backend/validation/rule_configs/CH001.yaml` ... `IRC001.yaml`
  - `backend/validation/config_loader.py` (loads, validates, and indexes `RuleConfig` by `rule_id`)
- **Key `RuleConfig` Fields:** `rule_id`, `version`, `enabled`, `description`, `default_severity`, `tolerance` (`value`, `unit`, `mode`, `relative_pct`), `min_input_confidence`, `clause` (`code`, `edition`, `clause_number`, `verification_status`), `suggested_action`, `approval` (`approved_by`, `effective_date`).

---

## 6. Migration Sequence

1. Define `RuleConfig` Pydantic schema + `config_loader.py` with strict validation tests.
2. Add `CH001.yaml` and wire `Ch001ChainageGapsRule` to read `tolerance` and `metadata` from `RuleConfig`.
3. Run `pytest` regression comparison to confirm identical `CH001` behavior.
4. Migrate remaining 9 rules (`CH002–IRC001`) to `rule_configs/*.yaml`.
5. Record active rule versions in `ValidationRunReport` for reproducibility.

---

## 7. Exact Files Likely to Change in P2.1

- **New:** `backend/validation/config_loader.py`, `backend/validation/rule_configs/*.yaml`, `tests/test_rule_config_loader.py`
- **Modified:** `backend/validation/base.py`, `backend/validation/engine.py`, `backend/validation/rules/*.py`

---

## 8. Open Questions & Blockers

- **No blockers** for P2.1.
- **Open Question:** Whether `Severity` enum alignment (`Critical`, `Major`, `Minor`, `Advisory`) should happen alongside P2.1 or in a dedicated P2.2 step (recommended: P2.2 to keep P2.1 pure refactor).
