# Vistaar — Validation Rule Catalogue & Benchmark Results

## 1. Validation Rule Catalogue (`v1.0.0`)

| Rule ID | Name | Severity | Scope | NH-753B Result |
| :--- | :--- | :---: | :--- | :--- |
| `CH001` | Chainage Gaps | `high` | `DESIGN` / `main_carriageway` TCS | Executed — `0` findings (`56,230 m` contiguous) |
| `CH002` | Chainage Overlaps | `high` | `DESIGN` / `main_carriageway` TCS | Executed — `0` findings |
| `CH003` | Structures Outside Project Limits | `high` | `DESIGN` vs `[116+670, 172+900]`; `EXISTING` vs `[118+745, 175+100]` | Executed — `0` findings |
| `XD001` | Structure Dimension Mismatches | `high` | Matched `Plan & Profile` ↔ `Schedule B` | Executed — `1` `unverified` (`XD001_ambig_pp_119`, Flyover `148+990`) |
| `XD002` | Project Length Inconsistencies | `high` | Alignment design span vs TCS sum | Executed — `0` findings (`56,230 m == 56,230 m`) |
| `BQ001` | Quantity × Rate Arithmetic | `high` | `BoqItem` with `quantity`, `rate`, `amount` | Executed — `4` `confirmed` (column-index row false positives; see Accuracy Review) |
| `BQ002` | Duplicate BOQ Items | `medium` | Intra-sheet `(file_name, section_name)` | Executed — `64` `unverified` (measurement height-band rows) |
| `BQ003` | BOQ Quantity vs Schedule | `medium` | Unambiguously mapped BOQ-to-schedule | **Skipped** (RECAP uses lump sums without 1:1 structure counts) |
| `CP001` | Missing Schedule / Drawing Refs | `medium` | Manifest categories + TCS reconciliation | Executed — `0` findings |
| `IRC001` | `IRC:SP:84-2019` Underpass Clearance | `Major` | `Provisional / Unverified` (Clause: Not independently verified) — Proposed `VUP >= 20m`, `LVUP >= 12m`, `SVUP >= 7m` from DPR `Schedule D p.2` & `Schedule B p.7 Table 1` | Executed — `0` findings |

> **IRC001 Provisional Verification Note:** The thresholds (`VUP >= 20 m`, `LVUP >= 12 m`, `SVUP >= 7 m`) are retained from DPR source references (`Schedule D p.2` and `Schedule B p.7 Table 1`). The applicable `IRC:SP:84-2019` clause number and thresholds have **not** been independently verified against the standalone IRC standard document, so `IRC001` is marked **Provisional / Unverified** (`Major` severity) and does not assert independent standards compliance.

---

## 2. Reproducible Benchmark Results (`benchmarks/latest_benchmark_results.json`)

### A. Seeded Ground-Truth Benchmark (`5.6 ms`, `100.0%` Evidence Coverage)
Modeled on NH-753B structures with 7 controlled defects and valid controls (including `EXISTING` structure inside `[118+745, 175+100]`):
- **Precision = `1.0`**, **Recall = `1.0`**, **False Positives = `0`**, **False Negatives = `0`** across `CH001`, `CH002`, `CH003`, `XD001`, `BQ001`, `BQ002`, `IRC001`.
- **Entity Matching:** `1` `exact_match`, `1` `ambiguous_match` (dimension conflict), `1` `unmatched` (outside limits).

### B. NH-753B Cached Performance & Memory (`tracemalloc`)
- Cold app startup: **`105.32 ms`** | Cached Demo Mode startup: **`19.29 ms`**
- `GET /health`: **`26.51 ms`** | `GET /api/v1/inventory`: **`51.33 ms`**
- `GET /api/v1/workbench/dashboard`: **`28.12 ms`** | `GET /api/v1/workbench/findings`: **`55.47 ms`**
- `GET /api/v1/workbench/findings/{id}/evidence`: **`957.5 ms`**
- `POST /api/v1/reports/pdf` (12 pages): **`193.7 ms`** | `POST /api/v1/reports/excel` (7 sheets): **`757.74 ms`** | `POST /api/v1/reports/audit`: **`133.29 ms`**
- Peak Python traced memory: **`7.803 MB`**
