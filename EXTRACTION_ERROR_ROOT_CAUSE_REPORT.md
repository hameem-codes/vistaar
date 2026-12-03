# NH-753B Complete 1,373 Extraction Error Root-Cause Report (Phase 7D.6.1)

## 1. Coverage Reconciliation
- **Total `formula_error` records directly inspected**: **`1,373` / `1,373` (100%)** from local processed `.jsonl` files.
- **Unknown records**: **`0`**

## 2. Breakdown by Source Workbook
| Workbook | Error Count |
|---|---:|
| `Cost Estimate - Road works (R4) (15.09.2026).xlsx` | 1,321 |
| `Curve Reports NH-753B.xlsx` | 52 |
| **Total** | **1,373** |

## 3. Breakdown by Excel Error Value
| Error Value | Count |
|---|---:|
| `#REF!` | 930 |
| `#N/A` | 404 |
| `#DIV/0!` | 38 |
| `#VALUE!` | 1 |
| **Total** | **1,373** |

## 4. Breakdown by Root-Cause Category
| Category | Count |
|---|---:|
| Direct source formula error (formula string contains `#REF!`/`#NAME?`/`#DIV/0!`/`#VALUE!`) | 404 |
| Cascading dependent formula error (upstream broken/missing reference) | 969 |
| **Total** | **1,373** |

## 5. Extractor Assessment
- **0 extractor defects** identified. All 1,373 records are genuine Excel formula errors (`#REF!`, `#N/A`, `#DIV/0!`, `#VALUE!`) present in the original DPR spreadsheets.
- **No code changes justified.**
