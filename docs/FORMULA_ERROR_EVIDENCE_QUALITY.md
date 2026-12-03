# NH-753B Formula Error Evidence Quality Audit (Task 02E)

## 1. Classification & Evidence Completeness (`1,373` total records)
- **Direct broken reference (`404`)**: Preserves exact formula, literal `#REF!`/`#NAME?` token, workbook, sheet, and cell.
- **Dependency-linked (`540`)**: Preserves `upstream_error_cells`, `upstream_cached_values`, `dependency_type` (`same-sheet`, `cross-sheet`, `range-derived`), and explicit limitation (*runtime propagation not verified*).
- **Independent evaluation error (`249`)**: Distinguishes `division-by-zero` (`#DIV/0!`), `lookup-related` (`#N/A`), and `evaluation-error` (`#VALUE!`).
- **Unresolved (`180`)**: All `180` assigned `unresolved_reason_code = missing_upstream_evidence` (no upstream error cell found in the extracted error set).

## 2. Regenerated Artifacts
- `data/processed/audits/formula_error_classification_summary.json`
- `data/processed/audits/formula_error_classification_details.csv`
