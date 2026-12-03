# NH-753B Formula Error Root-Cause Grouping (Task 03A)

## 1. Grouping Algorithm
`scripts/formula_error_grouper.py` reads `data/processed/audits/formula_error_classification_details.csv`, builds a workbook-scoped directed dependency graph `(file_name, sheet, cell)`, computes weakly connected components among `direct_broken_reference` and `dependency_linked` records, detects cycles via DFS (`cyclic_group`), and emits `standalone_error` / `unresolved` groups for unlinked records. Group IDs are deterministic SHA-1 hashes (`grp_`/`cyc_`/`std_`/`unr_`).

## 2. NH-753B Grouping Summary (`1,373` / `1,373` reconciled)
- **Total groups**: `665`
- **Root candidates**: `417`
- **Dependency members**: `527`
- **Standalone errors**: `249`
- **Unresolved records**: `180`
- **Cyclic groups**: `0`
- **Largest group size**: `181`

## 3. Generated Artifacts
- `data/processed/audits/formula_error_groups.json`
- `data/processed/audits/formula_error_group_summary.json`
- `data/processed/audits/formula_error_group_members.csv`
