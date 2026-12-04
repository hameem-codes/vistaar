# Vistaar – Infrastructure Intelligence & Validation Platform

Backend foundation for ingesting, normalizing, cross-referencing, and validating National Highway Detailed Project Report (DPR) packages.

The existing `./Datasets` folder (containing the NH-753B DPR sample package) is treated strictly as a **read-only source of truth** and is never modified, moved, renamed, or duplicated.

---

## Architecture Overview

```text
Vistaar/
├── Datasets/                  # Read-only source-of-truth DPR package (git-ignored)
├── backend/
│   ├── main.py                # FastAPI application factory & router wiring
│   ├── config.py              # Environment-driven settings (VISTAAR_DATASETS_DIR)
│   ├── api/
│   │   └── routes/
│   │       ├── health.py      # GET /health
│   │       └── inventory.py   # GET /api/v1/inventory
│   ├── inventory/             # Read-only dataset discovery & classification
│   ├── extraction/            # [Foundation] Format-specific document parsers
│   ├── normalization/         # [Foundation] Canonicalization of units, chainages, costs
│   ├── matching/              # [Foundation] Cross-document entity linking
│   ├── validation/            # [Foundation] Engineering & consistency rules (not yet implemented)
│   └── provenance/            # [Foundation] Source evidence & audit trail tracking
└── tests/                     # Automated pytest suite
```

---

## Setup & Installation

### Prerequisites
- Python `3.11`–`3.13` (configured for `3.12` via `.python-version`)
- [`uv`](https://docs.astral.sh/uv/) package manager

### Install Dependencies
```powershell
uv sync --extra dev
```

### Environment Configuration
Copy `.env.example` to `.env` if you need to override defaults:
```powershell
Copy-Item .env.example .env
```

Key environment variables:
- `VISTAAR_DATASETS_DIR` — Path to the read-only DPR dataset directory (default: `./Datasets`).
- `VISTAAR_HOST` — Bind host for Uvicorn (default: `127.0.0.1`).
- `VISTAAR_PORT` — Bind port for Uvicorn (default: `8000`).

---

## Running the Backend

Start the FastAPI development server:
```powershell
uv run uvicorn backend.main:app --reload
```

### Available Endpoints
- `GET /health` — Service health check and `Datasets` directory accessibility status.
- `GET /api/v1/inventory` — Read-only recursive scan of `VISTAAR_DATASETS_DIR` classifying `pdf`, `xlsx`, `pptx`, and `kmz` files with sizes, timestamps, and `discovered` processing status. Supports optional `?doc_format=pdf|xlsx|pptx|kmz`.
- `GET /docs` — Interactive OpenAPI (Swagger) documentation.

---

## Running Tests

```powershell
uv run pytest -v
```


## Fresh-Environment Bootstrap & Dataset Portability (Windows PowerShell)

1. **Bootstrap storage, SQLite schemas, and dataset manifest**:
   ```powershell
   .venv\Scripts\python.exe scripts\bootstrap.py
   ```
   Optional demo project fixture (without requiring the 680 MB dataset):
   ```powershell
   .venv\Scripts\python.exe scripts\bootstrap.py --demo-fixture
   ```
2. **Start Backend & Frontend**:
   ```powershell
   .venv\Scripts\uvicorn.exe backend.main:app --host 127.0.0.1 --port 8000
   cd frontend; npm run dev -- --port 5173
   ```
