# VISTAAR — P2.3B3.0: PRD Rule Reconciliation Audit

**Date:** 2026-12-05  
**Scope:** Audit-only reconciliation of all 10 validation rules (`CH001–IRC001`) and `backend/validation/rule_configs/*.yaml` against PRD v3 Final (1 December 2026). No code or config files were modified.

---

## 1. Executive Summary

- **Compliant (4):** `CH001`, `CH002`, `CH003`, `IRC001` (provisional).
- **Partial (1):** `XD002` (tolerance `max(10 m, 0.5%)` matches, but `default_severity` in `XD002.yaml` is `high` -> `Major` instead of `Critical`).
- **Non-Compliant (5):** `XD001`, `BQ001`, `BQ002`, `BQ003`, `CP001`.
- **Test Baseline:** `.venv\Scripts\pytest.exe -q` -> **129 passed, 1 skipped, 2 warnings in 46.60s**.

---

## 2. Rule-by-Rule PRD v3 Reconciliation Table

| Rule ID | PRD v3 Requirement | Current YAML / Code | Classification | Remaining Gap |
|---|---|---|---|---|
| `CH001` | Gap > 1 m; `Major` | `tolerance: 1.0 m`, `default_severity: high` (`Major`) | **COMPLIANT** | None |
| `CH002` | Overlap > 1 m; `Major` | `tolerance: 1.0 m`, `default_severity: high` (`Major`) | **COMPLIANT** | None |
| `CH003` | Project limits 0 m; `Major` | `tolerance: 0.0 m`, `default_severity: high` (`Major`) | **COMPLIANT** | None |
| `XD001` | `max(0.05 m, 1%)`; `Major` (`Critical` if primary design param) | `0.05 m` fixed; always `Major` | **NON-COMPLIANT** | Add `1%` relative term & `Critical` escalation for bridges/ROBs |
| `XD002` | `max(10 m, 0.5%)`; `Critical` | `max(10.0 m, 0.5%)`; `Major` (`high`) | **PARTIAL** | Update `XD002.yaml` `default_severity` to `Critical` |
| `BQ001` | `max(Rs 1, 0.1%)`; `Minor` (`Major` > Rs 10,000) | `max(1.0, 0.5%)`; always `Major` (`high`) | **NON-COMPLIANT** | Change `0.5% -> 0.1%`, default `Minor`, escalate `> Rs 10,000` to `Major` |
| `BQ002` | Exact item code or fuzzy `> 0.95`; `Major` (code) / `Advisory` (desc+unit+rate) | Exact normalized tuple; `Minor` (`medium`) | **NON-COMPLIANT** | Add fuzzy `> 0.95` & `Major`/`Advisory` severity split |
| `BQ003` | `max(1%, unit min)`; `Major` | `0.05 km` fixed; `Minor` (`medium`); skipped on NH-753B | **NON-COMPLIANT** | Update tolerance/severity; preserve honest skip when unmapped |
| `CP001` | Missing scheduled structure drawing; `Advisory` | Missing DPR categories & single-source TCS; `Minor` (`medium`) | **NON-COMPLIANT** | Add scheduled-structure-without-matched-drawing check (`Advisory`) |
| `IRC001` | `Major` while provisional; `Critical` only after verification gate | `VUP 20 / LVUP 12 / SVUP 7`; `Major`; `Provisional / Unverified` | **COMPLIANT** | Keep provisional until IRC:SP:84-2019 clause is independently verified |

---

## 3. Recommended Bounded Implementation Sequence

1. **P2.3B3.1:** Update `XD002` (`Critical`), `XD001` (`max(0.05 m, 1%)` + `Critical` escalation), and `BQ001` (`max(Rs 1, 0.1%)` + `Minor`/`Major` > Rs 10,000).
2. **P2.3B3.2:** Update `BQ002` (fuzzy `> 0.95` + `Major`/`Advisory`), `BQ003` (`max(1%, unit min)` + `Major`), and `CP001` (`Advisory` + missing scheduled structure drawing).
