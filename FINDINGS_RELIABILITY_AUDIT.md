# Findings Reliability & Extraction Error Audit (Phase 7D.3)

## 1. Validation Run Audited
- **Run ID**: `val_20261203T152252Z_e49b7b13`
- **Total Findings**: `37` (`37` `unverified`, `0` `confirmed`)
- **Breakdown by Rule**:
  - `BQ002`: `36` findings (down from `64` — `28` repeated measurement height-band false positives eliminated)
  - `XD001`: `1` finding (ambiguous flyover match around chainage `148+990`)
  - `BQ001`: `0` findings (down from `4` — all `4` column-index false positives eliminated)

## 2. Classification of Remaining 37 Findings
- **BQ002 (36 findings)**: `Unverified discrepancy` — repeated BOQ descriptions sharing identical `item_code`, `unit`, `quantity`, `rate`, and `amount` within the same sheet/section.
- **XD001 (1 finding)**: `Ambiguous` — cross-document flyover match around `148+990` flagged as `AMBIGUOUS_MATCH` for officer review.

## 3. Extraction Errors (1,373 total)
- `1,373` `formula_error` records recorded across Excel/PDF extraction (e.g., spreadsheet formula evaluation / `#REF!` / `#VALUE!` / unparsed cells).

## 4. Skipped Validation
- `BQ003`: Skipped because reliable 1-to-1 BOQ-to-Schedule quantity mapping is not yet established.
