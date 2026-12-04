# VISTAAR — P2.3A: PRD Rule Definition Reconciliation

**Date:** 2026-12-05  
**Scope:** Inspection and reconciliation of `backend/validation/rule_configs/*.yaml` against `PRD v3 (Final) DPR Intelligence & Validation Workbench.pdf` (1 December 2026). No tolerances, severities, or rule logic were modified.

---

## 1. Ten-Rule PRD Reconciliation Matrix

| Rule ID | Tolerance (Current YAML vs PRD v3) | Severity (Current vs PRD v3) | Escalation & Confidence | Clause & Verification | Overall |
|---|---|---|---|---|---|
| `CH001` | `1.0 m` abs vs `> 1 m` (**MATCH**) | `high` vs `Major` (**MISMATCH**) | None | None | **PARTIAL** |
| `CH002` | `1.0 m` abs vs `> 1 m` (**MATCH**) | `high` vs `Major` (**MISMATCH**) | None | None | **PARTIAL** |
| `CH003` | `0.0 m` abs vs `0 m` (**MATCH**) | `high` vs `Major` (**MISMATCH**) | None | None | **PARTIAL** |
| `XD001` | `0.05 m` abs vs `max(0.05 m, 1%)` (**MISMATCH**) | `high` vs `Major` / `Critical` (**MISMATCH**) | Missing `Critical` on primary design param | None | **MISMATCH** |
| `XD002` | `max(10.0 m, 0.5%)` vs `max(10 m, 0.5%)` (**MATCH**) | `high` vs `Critical` (**MISMATCH**) | None | None | **PARTIAL** |
| `BQ001` | `max(1.0, 0.5%)` vs `max(Rs 1, 0.1%)` (**MISMATCH**) | `high` vs `Minor` / `Major` (**MISMATCH**) | Missing `Minor -> Major` escalation | None | **MISMATCH** |
| `BQ002` | Exact tuple vs `exact code` or `fuzzy > 0.95` (**MISMATCH**) | `medium` vs `Major` / `Advisory` (**MISMATCH**) | Missing `Major` (code) / `Advisory` (desc+unit+rate) | None | **MISMATCH** |
| `BQ003` | `0.05 km` abs vs `max(1%, unit min)` (**MISMATCH**) | `medium` vs `Major` (**MISMATCH**) | None | None | **MISMATCH** |
| `CP001` | Missing DPR categories vs missing scheduled structure drawing (**MISMATCH**) | `medium` vs `Advisory` (**MISMATCH**) | None | None | **MISMATCH** |
| `IRC001` | `VUP 20 / LVUP 12 / SVUP 7` (**MATCH** provisional) | `high` vs `Major` provisional (**MISMATCH**) | Gate: `Critical` only after verification | `IRC:SP:84-2019` / `Provisional / Unverified` (**MATCH**) | **PARTIAL** |

---

## 2. Required YAML Field Hardening

- `CH003`: Require `tolerance` explicitly in `RuleConfig` for `CH003` (no silent `0.0` fallback).
- `BQ002`: Require `parameters.min_description_length` explicitly (no silent `4` fallback).
- `CP001`: Require `parameters.expected_dpr_categories` explicitly (no silent `_EXPECTED_DPR_CATEGORIES` fallback).
- `IRC001`: Require `parameters.min_horizontal_clearance_m` explicitly (no silent `_IRC_SP_84_2019_MIN_HORIZONTAL_CLEARANCE_M` fallback).

---

## 3. Severity Architecture Proposal

- **Current Enum:** `critical`, `high`, `medium`, `low`, `info` (`backend/validation/models.py`).
- **PRD v3 Enum:** `Critical`, `Major`, `Minor`, `Advisory`.
- **Safe Migration Approach (for P2.3B):**
  1. Introduce PRD severity labels (`Critical`, `Major`, `Minor`, `Advisory`) or map `high -> Major`, `medium -> Minor`, `low/info -> Advisory` at the `Severity` enum / serializer boundary with backward-compatible input aliases so existing cached JSON/SQLite artifacts remain readable.
  2. Update `frontend/src/data/findingsMockData.ts` and `ValidationPage.tsx` / `FindingsPage.tsx` / `ReportsPage.tsx` severity badges to display `Critical / Major / Minor / Advisory`.

---

## 4. IRC001 Verification Gate

- `IRC001` **must remain provisional** (`Provisional / Unverified`) until:
  1. The exact `IRC:SP:84-2019` clause text is read from the official standard PDF.
  2. Code, edition, and clause number are recorded in `IRC001.yaml`.
  3. An expert or second team member confirms the encoded values in `approval`.

---

## 5. Exact Implementation Plan for P2.3B

1. Harden `CH003`, `BQ002`, `CP001`, `IRC001` to require their YAML parameters without silent Python fallbacks.
2. Align `Severity` enum / display mapping (`Critical`, `Major`, `Minor`, `Advisory`).
3. Update `XD001` (`max(0.05 m, 1%)` + `Critical` on primary design parameters), `XD002` (`Critical`), `BQ001` (`max(Rs 1, 0.1%)` + `Minor`/`Major` escalation), `BQ002` (fuzzy `> 0.95` + `Major`/`Advisory`), `BQ003` (`max(1%, unit min)` + `Major`), `CP001` (`Advisory`).
4. Add `min_input_confidence: 0.80` enforcement and severity rationale on findings.
