# Vistaar — Demo Runbook

## 1. Prerequisites & Environment
- Python `.venv` with `requirements.txt` / FastAPI + Uvicorn installed.
- Node.js + `frontend/node_modules` installed.
- NH-753B dataset located in repository-root `Datasets/` (`15` files, `680.688 MiB`).

## 2. Startup Commands
- **Backend (Port 8000)**:
  ```powershell
  .venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
  ```
- **Frontend (Port 5173)**:
  ```powershell
  Set-Location frontend
  npm run dev -- --port 5173
  ```
- Open `http://localhost:5173` in Chrome/Edge.

## 3. Cached Demo & Recovery
- Processed extraction JSONL files, SQLite workbench DB (`vistaar_workbench.db`), and latest validation report (`val_20261203T152827Z_71e4f803`) persist across backend restarts.
- If live re-extraction is slow or interrupted, use `GET /api/v1/demo/status`, `GET /api/v1/validation/latest`, and `GET /api/v1/workbench/findings` (already hydrated on startup).
- To re-run validation: click **Run Validation** in `Overview` or `Validation` (`POST /api/v1/validation/run`).
- To generate PDF report: click **Generate Report** in `Reports` (`POST /api/v1/reports/pdf`).
