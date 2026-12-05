# Phase 3, Task 12: Validation Rules & Engineering Correctness Audit

**Audit Date:** 2026-12-05  
**Scope:** Strictly read-only audit of `backend/validation/` against PRD v3 and Review v2.

---

## 1. Repository Baseline & YAML Rule Inventory

- **Branch & Commit:** `main...origin/main` @ `23f2376` (with Tasks 01–11 uncommitted changes preserved).
- **YAML Configs (`backend/validation/rule_configs/*.yaml`):**
  - `BQ001.yaml`: `Minor`, `max_of(1.0 INR, 0.1%)`, `min_input_confidence: None`
  - `BQ002.yaml`: `Advisory`, `min_input_confidence: None`
  - `BQ003.yaml`: `medium` (**mismatch**: PRD requires `Major`), `0.05 km` (**mismatch**: PRD requires `max(1%, unit min)`), `min_input_confidence: None`
  - `CH001.yaml`: `high` (`Major`), `1.0 m`, `min_input_confidence: None`
  - `CH002.yaml`: `high` (`Major`), `1.0 m`, `min_input_confidence: None`
  - `CH003.yaml`: `high` (`Major`), `0.0 m`, `min_input_confidence: None`
  - `CP001.yaml`: `medium` (**mismatch**: PRD requires `Advisory`), `min_input_confidence: None`
  - `IRC001.yaml`: `high` (`Major`), `clause_number: "Not independently verified"`, `verification_status: "Provisional / Unverified"`
  - `XD001.yaml`: `Major`, `max_of(0.05 m, 1.0%)`, `min_input_confidence: None`
  - `XD002.yaml`: `Critical`, `max_of(10.0 m, 0.5%)`, `min_input_confidence: None`

---

## 2. Key Audit Findings

1. **CP001 (`completeness_rules.py` & `CP001.yaml`):** Currently `medium` (Minor) instead of `Advisory`.
2. **BQ003 (`boq_rules.py` & `BQ003.yaml`):** Currently `medium` (Minor) instead of `Major`; skipped on NH-753B due to RECAP lump-sum items without a reliable schedule-to-BOQ crosswalk.
3. **Severity Rubric & Rationale (`base.py:100`):** `BQ001` and `XD001` implement escalation, but `severity_rationale` is generic and does not cite the specific rubric line/threshold that triggered.
4. **Formula Errors (`formula_errors.py`):** Grouped into `665` root-cause groups, but not yet emitted as first-class `ValidationFinding`s.
5. **YAML `min_input_confidence`:** `None` across all 10 YAML files; confidence gating is not yet driven by YAML.
6. **IRC001 Credibility:** Correctly remains `Provisional / Unverified` until independent clause-text and edition verification.

---

## 3. Prioritized Phase 3 Implementation Sequence

1. **Task 13:** Align `CP001.yaml` (`Advisory`), `BQ003.yaml` (`Major`), and populate `min_input_confidence: 0.80` across all 10 YAML configs + enforce in `base.py` / `engine.py`.
2. **Task 14:** Implement condition-specific `severity_rationale` citing the exact PRD rubric line and escalation trigger.
3. **Task 15:** Surface Excel formula-error groups as first-class `ValidationFinding`s (preserving root-cause grouping).
4. **Task 16:** Complete `BQ003` safe crosswalk / skipped-with-evidence handling.
5. **Task 17:** Independent `IRC001` clause verification (requires teammate sign-off).
