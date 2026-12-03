# XD001 Flyover Ambiguity Investigation (Phase 7D.7)

## 1. Finding Inspected
- **Finding ID**: `XD001_ambig_pp_119` (`val_20261203T152827Z_71e4f803`)
- **Rule**: `XD001` (`high`, `unverified`, `officer_decision: pending`)
- **Extracted Value**: `FLYOVER @ 148+990 (4X35+8X30m)`

## 2. Source Evidence
1. `NH 753B - Plan & Profile.pdf` — `page:36:structure_candidate:3` (`chainage_context: "service_or_slip_road"`)
2. `Schedule B (NH-753B).pdf` — `page:14:table:1`

## 3. Root Cause & Classification
- **Classification**: **Ambiguous due to conflicting evidence** (legitimate ambiguity retained for officer review).
- **Cause**: Span dimensions around `FLYOVER @ 148+990 (4X35+8X30m)` conflict with nearby candidate(s) between Plan & Profile (p. 36) and Schedule B (p. 14, Table 1).
- **Code Changes**: None justified — `matcher.py` correctly refuses to silently merge conflicting candidates.
