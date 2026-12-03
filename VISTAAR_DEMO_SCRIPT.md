# Vistaar — 5-Minute NHAI Innovation Hackathon 8.0 Demo Script

1. **Problem (0:00–0:35)**: NHAI DPR packages span hundreds of pages across PDFs, Excel cost estimates, PPTX presentations, and KMZ alignments. Manual cross-checking is slow and error-prone.
2. **Dataset (`Documents`, 0:35–1:10)**: Show the 15 NH-753B source files (`680.688 MiB`) in `Documents` with live PDF, Excel, PPTX, and KMZ previews.
3. **Extraction (`Extraction`, 1:10–1:55)**: Show `183,124` extracted records (`708` tables, `126` chainage records, `418` structures, `1,160` BOQ items) with page/sheet/cell provenance and `1,373` source Excel `#REF!`/`#N/A`/`#DIV/0!`/`#VALUE!` formula errors surfaced transparently.
4. **Validation (`Validation`, 1:55–2:35)**: Show `val_20261203T152827Z_71e4f803` (`9 / 10` rules executed, `90%` coverage, `BQ003` honestly skipped).
5. **Findings (`Findings`, 2:35–3:15)**: Show how eliminating `BQ001` column-index and `BQ002` height-band false positives narrowed `69` findings down to **`1` genuine ambiguous discrepancy**: `XD001_ambig_pp_119` (`FLYOVER @ 148+990 (4X35+8X30m)`).
6. **Evidence & Review Workbench (`Review Workbench`, 3:15–4:10)**: Inspect `NH 753B - Plan & Profile.pdf` (page 36) and `Schedule B (NH-753B).pdf` (page 14, Table 1), and walk through the officer `Accept` / `Reject` / `Investigate` + SQLite audit workflow.
7. **Reports & Limitations (`Reports`, 4:10–5:00)**: Generate/export PDF, JSON, and CSV reports, and transparently note current limitations (`BQ003` skipped pending BOQ-to-Schedule crosswalk; `IRC001` checked against DPR Schedule B/D citations; `Settings`/`Projects` frontend-local).
