# Vistaar — System Architecture, Setup & API Reference

**Core Principle:** *AI extracts. Code validates. Officer decides.*

Vistaar is a modular FastAPI backend for ingesting, normalizing, cross-referencing, and deterministically validating National Highway Detailed Project Report (DPR) packages while preserving 100% source provenance and human-in-the-loop officer accountability.

---

## 1. Layered Architecture

```text
Datasets/ (Read-Only Source of Truth — NH-753B, 15 files, 680.69 MiB)
   │
   ▼  [Phase 1: backend/inventory]
DatasetInventoryReport (15 classified PDF/XLSX/PPTX/KMZ files)
   │
   ▼  [Phase 2: backend/extraction + backend/provenance]
processed_data/documents/<doc_id>.jsonl (183,124 records, 100% provenance)
processed_data/manifest.json (fingerprint-based idempotency)
   │
   ▼  [Phase 3: backend/normalization + backend/matching]
processed_data/normalized/*.json (126 TCS, 179 PP, 114 SchA, 125 SchB, 1,160 BOQ)
processed_data/normalized/matching_report.json (305 deterministic match evaluations)
   │
   ▼  [Phase 4: backend/validation]
processed_data/validation/validation_report.json (10 rules, 69 findings, 100% evidence)
   │
   ▼  [Phase 5: backend/workbench]
processed_data/vistaar_workbench.db (SQLite: findings, reviews, append-only audit, corrections)
   │
   ▼  [Phase 6: backend/reporting]
processed_data/exports/ (12-page PDF, 7-sheet Excel, Audit JSON, Cached Demo Mode)
```

---

## 2. Setup & Execution

```powershell
# 1. Install dependencies (Python 3.12 via uv)
uv sync --extra dev

# 2. Configure environment (optional; defaults to ./Datasets and ./processed_data)
Copy-Item .env.example .env

# 3. Start API server (standard or Cached Demo Mode)
$env:VISTAAR_DEMO_MODE="true"
uv run uvicorn backend.main:app --host 127.0.0.1 --port 8000

# 4. Run full automated test suite
uv run pytest -v

# 5. Run reproducible benchmark
uv run python -m benchmarks.run_benchmark
```

---

## 3. API Endpoint Reference

| Group | Method & Path | Purpose |
| :--- | :--- | :--- |
| **Health** | `GET /health` | Service health and `Datasets/` accessibility check |
| **Inventory** | `GET /api/v1/inventory` | Read-only scan & classification (`?doc_format=`) |
| **Extraction** | `POST /api/v1/extraction/run` | Run idempotent format-specific extraction |
| **Extraction** | `GET /api/v1/extraction/status` | View `manifest.json` per-document status |
| **Normalization** | `POST /api/v1/normalization/run` | Normalize entities & run deterministic matching |
| **Validation** | `GET /api/v1/validation/rules` | List registered validation rules & metadata |
| **Validation** | `POST /api/v1/validation/run` | Execute rules & sync findings into workbench |
| **Workbench** | `GET /api/v1/workbench/findings` | List/filter findings (`rule_id`, `severity`, `verification_status`, `officer_decision`) |
| **Workbench** | `GET /api/v1/workbench/findings/{id}` | Retrieve single finding detail |
| **Workbench** | `GET /api/v1/workbench/findings/{id}/evidence` | Retrieve provenance + real JSONL context |
| **Workbench** | `POST /api/v1/workbench/findings/{id}/review` | Submit `accept`, `reject`, `mark_for_investigation`, or `add_remark` |
| **Workbench** | `GET /api/v1/workbench/findings/{id}/audit` | Retrieve append-only audit trail |
| **Workbench** | `POST /api/v1/workbench/findings/{id}/correct` | Submit manual correction & optionally revalidate affected rule |
| **Workbench** | `GET /api/v1/workbench/findings/{id}/corrections` | Retrieve manual correction history |
| **Workbench** | `GET /api/v1/workbench/dashboard` | Executive dashboard counts |
| **Reporting** | `POST /api/v1/reports/pdf` | Generate multi-page PDF DPR validation report |
| **Reporting** | `POST /api/v1/reports/excel` | Generate 7-sheet Excel workbook |
| **Reporting** | `POST /api/v1/reports/audit` | Export read-only audit JSON snapshot |
| **Demo Mode** | `GET /api/v1/demo/status` | Cached Demo Mode status & cached run timestamp |
| **Demo Mode** | `POST /api/v1/demo/reset` | Safely reset demo review decisions to `pending` |
