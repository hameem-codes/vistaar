# Vistaar — Live Browser Smoke Test Report (Phase 7E.2)

## 1. Environment
- **Backend**: `uvicorn backend.main:app --host 127.0.0.1 --port 8000`
- **Frontend**: `vite --port 5173`
- **Automation Tool**: Playwright MCP

## 2. Desktop & Mobile Viewport Matrix
All **9 navigation areas** (`Overview`, `Documents`, `Extraction`, `Validation`, `Findings`, `Review Workbench`, `Reports`, `Settings`, `Projects`) were tested across **4 viewports** (`1920×1080`, `1600×900`, `1366×768`, and `375×812` mobile):
- **36 / 36 checks passed** with `horizontalOverflow = false` (`scrollWidth <= innerWidth`) and expected `<h1>` headings rendered.
- On `375×812`, the mobile drawer (`Open navigation menu`) opened, navigated across all 9 tabs, and closed cleanly.

## 3. Critical Workflow & Console/Network Checks
- `Findings`: Displays live `XD001_ambig_pp_119` finding from `val_20261203T152827Z_71e4f803`.
- `Review Workbench`: Loads `XD001_ambig_pp_119` from `/api/v1/workbench/findings`, fetches evidence & audit trail, and disables `Confirm Decision` until a decision is selected.
- `Reports`: Displays live validation run ID `val_20261203T152827Z_71e4f803` and metrics.
- **Console Errors**: `0` JavaScript runtime errors (only `favicon.ico` 404).
- **API Requests**: All `/api/v1/*` requests returned `200 OK`.
- **Untested in automated run**: Mutating `Accept`/`Reject`/`Investigate` submission in the live DB was not triggered to avoid altering the clean `val_20261203T152827Z_71e4f803` demo state.
