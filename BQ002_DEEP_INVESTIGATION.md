# BQ002 Remaining 36 Findings Deep Investigation (Phase 7D.4)

## 1. Summary of All 36 Findings (`val_20261203T152252Z_e49b7b13`)
- **Total BQ002 Findings**: `36`
- **Source Breakdown**:
  - `Cost Estimate - Road works (R4) (15.09.2026).xlsx`: **34 findings** across measurement sheets:
    - `MES Retaining wall.`: `21`
    - `MES Sesa Retaining wall`: `9`
    - `MEAS. OF FURNITURE`: `2`
    - `MES Light`: `1`
    - `MES Retaining wall`: `1`
  - `PATSC PPT (NH-753B) Netrang-Sagbara (R02).pptx`: **2 findings** (`unspecified` section: `'Structure'`, `'Sub-Total'`)

## 2. Root Cause & Classification
1. **Measurement-Sheet Height-Band Rows (`30` findings in `MES Retaining wall.` & `MES Sesa Retaining wall`)**:
   - **Classification**: **Legitimate repeated measurement** (false positive).
   - **Cause**: Numeric retaining-wall height values (`1.0`, `1.2`, `1.5`, `1.7`, `2.0`, etc.) are extracted as `item_description` with `rate=None, amount=None` across multiple chainage/side blocks on measurement sheets.
2. **Other Measurement-Sheet Rows (`4` findings in `MEAS. OF FURNITURE`, `MES Light`, `MES Retaining wall`)**:
   - **Classification**: **Legitimate repeated measurement / Ambiguous** — measurement sheets (`MES*` / `MEAS*`) repeat item descriptions across locations/chainages without `rate`/`amount`.
3. **PPTX Summary Slide Rows (`2` findings in `PATSC PPT ...pptx`)**:
   - **Classification**: **False positive** (`'Structure'` and `'Sub-Total'` on presentation slides, not billable BOQ line items).

## 3. Recommended Code Change (For Next Implementation Phase)
- Scope `BQ002` to billable BOQ/Abstract sheets (or require non-numeric `item_description` and non-null `rate`/`amount`, and normalize hyphenated `"sub-total"` in `_IGNORED_DESCRIPTIONS`) rather than flagging measurement-sheet height bands and PPTX slide summaries.
- Per Phase 7D.4 scope, no rule code was modified in this investigation phase.
