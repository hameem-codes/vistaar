# Vistaar — NHAI Innovation Hackathon 8.0 Demo Walkthrough

1. **Start in Cached Demo Mode (`19.29 ms` hydration, zero `Datasets/` reprocessing):**
   ```powershell
   $env:VISTAAR_DEMO_MODE="true"
   uv run uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```
2. **Verify Demo & Dataset Health:**
   - `GET /health` -> `"status": "healthy"`, `"datasets_accessible": true`
   - `GET /api/v1/demo/status` -> `"demo_mode": true`, `"validation_run_id": "val_20261201T205201Z_7c538949"`, `"restored_findings_count": 69`
   - `GET /api/v1/inventory` -> 15 classified NH-753B files (`680.688 MiB`).
3. **Inspect Workbench Dashboard & Ambiguous Real Finding:**
   - `GET /api/v1/workbench/dashboard` -> `69` findings (`4` confirmed, `65` unverified, `69` pending, `1` skipped `BQ003`).
   - `GET /api/v1/workbench/findings/XD001_ambig_pp_119` -> Flyover `@ 148+990 (4X35+8X30m)` flagged as `unverified` (never forced!).
   - `GET /api/v1/workbench/findings/XD001_ambig_pp_119/evidence` -> Exact `NH 753B - Plan & Profile.pdf` page provenance.
4. **Demonstrate Officer Review & Append-Only Audit Trail:**
   - `POST /api/v1/workbench/findings/XD001_ambig_pp_119/review` (`mark_for_investigation` -> `accept` with reason).
   - `GET /api/v1/workbench/findings/XD001_ambig_pp_119/audit` -> Immutable state-transition log.
5. **Demonstrate Manual Correction & Targeted Revalidation:**
   - `POST /api/v1/workbench/findings/BQ001_boq_278/correct` (`revalidate: true`) -> Reruns only `BQ001`, preserving original value and all other findings/decisions.
6. **Generate Exports & Reset Demo:**
   - `POST /api/v1/reports/pdf` -> 12-page DPR Validation PDF.
   - `POST /api/v1/reports/excel` -> 7-sheet Excel workbook.
   - `POST /api/v1/reports/audit` -> Read-only Audit JSON.
   - `POST /api/v1/demo/reset` -> Safely resets officer decisions back to `pending` for the next judge!
