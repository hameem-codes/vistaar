# Vistaar — Nine-Section Frontend Integration Audit (Task 05C)

## 1. Nine-Section Implementation Matrix

| # | Section | Page Component | Classification | Summary of Observed State |
|---|---|---|---|---|
| 1 | **Overview** | `OverviewPage.tsx` | **Fully implemented with real backend data** | Fetches `OverviewDataBundle` via `../api/vistaar` (project summary, documents, findings, validation status). |
| 2 | **Documents** | `DocumentsPage.tsx` | **Fully implemented with real backend data** | Uses `../api/vistaar` inventory endpoints for document list, metadata, and processing status. |
| 3 | **Extraction** | `ExtractionPage.tsx` | **Fully implemented with real backend data** | Uses `../api/vistaar` extraction, formula-error groups, cell evidence, officer review, and historical snapshot viewer (`ReviewEvidenceViewer.tsx`). |
| 4 | **Validation** | `ValidationPage.tsx` | **Fully implemented with real backend data** | Uses `../api/vistaar` validation run, rule summaries, and standards metadata. |
| 5 | **Findings** | `FindingsPage.tsx` | **Partially implemented** | Uses `FindingDetailResponse`, `FindingsListResponse`, `triggerPdfReport` from `../api/vistaar`, but still imports `MockFinding`, `MockSeverity`, `MockSourceReference` types/adapters from `../data/findingsMockData`. |
| 6 | **Review Workbench** | `ReviewWorkbenchPage.tsx` | **Partially implemented** | Calls real backend endpoints (`fetchWorkbenchFindings`, `fetchFindingEvidence`, `fetchFindingAudit`, `submitFindingReview`, `submitManualCorrection`), but maps responses into `MockReviewFinding` (`../data/reviewMockData`) and `MockSeverity` (`../data/findingsMockData`). |
| 7 | **Reports** | `ReportsPage.tsx` | **Partially implemented** | Calls `triggerPdfReport` from `../api/vistaar`; Excel/JSON export triggers and persistent backend report history/file-download streaming are not yet wired (report history is session-local React state). |
| 8 | **Settings** | `SettingsPage.tsx` | **Partially implemented** | Imports `../api/vistaar` (e.g., demo status/reset), while UI-only preferences remain local state. |
| 9 | **Projects** | `ProjectsPage.tsx` | **Demo/mock data** | Imports exclusively from `../data/projectsDemoData` with no `../api/vistaar` integration. |

## 2. Backend Integration Matrix

- **Used API modules**: `inventory.py`, `extraction.py`, `formula_errors.py`, `validation.py`, `workbench.py`, `reporting.py` (`POST /api/v1/reports/pdf`).
- **Available on backend but unused/underused on frontend**:
  - `POST /api/v1/reports/excel` and `POST /api/v1/reports/audit` (not wired in `ReportsPage.tsx`).
- **Missing backend capabilities**:
  - Direct browser file-download streaming (`FileResponse` / `GET /api/v1/reports/download/...`).
  - Persistent report generation history in SQLite.
  - Multi-project CRUD and `project_id`-scoped filtering across all endpoints.

## 3. Placeholder & Mock-Data Inventory

- `frontend/src/data/projectsDemoData.ts`: Used by `ProjectsPage.tsx` (static demo project list).
- `frontend/src/data/findingsMockData.ts`: Type/adapter imports in `FindingsPage.tsx` and `ReviewWorkbenchPage.tsx`.
- `frontend/src/data/reviewMockData.ts`: `MockReviewFinding` adapter target in `ReviewWorkbenchPage.tsx`.

## 4. Multi-Project Limitations

- All backend data routes (`inventory`, `extraction`, `formula_errors`, `validation`, `workbench`, `reporting`) read from the single active `Settings.resolved_processed_data_dir` and `Settings.resolved_datasets_dir`.
- Selecting a different project in `ProjectsPage.tsx` does **not** switch backend `processed_data_dir` or filter findings/reviews by `project_id`.

## 5. Browser QA Findings (Observed at `1600×900`)

- **Overview, Extraction (`Errors` tab + `ReviewEvidenceViewer`), Review Workbench**: Rendered cleanly with `horizontalOverflow: false` when Uvicorn (`:8000`) and Vite (`:5173`) were running.
- **SPA Routing Note**: Navigating directly to `/extraction` renders `Overview` by default; sidebar navigation (`Extraction`, `Review Workbench`) switches the active view.

## 6. PRD Requirements Still Missing

1. Real multi-project backend isolation (`project_id` scoping) and `ProjectsPage.tsx` API integration.
2. Direct PDF/Excel/JSON file download streaming and persistent report history in `ReportsPage.tsx`.
3. Integration of Formula Error Group reviews & evidence snapshots into PDF/Excel/JSON exports.
4. Removal of remaining `Mock*` adapter types in `FindingsPage.tsx` and `ReviewWorkbenchPage.tsx`.

## 7. Recommended Implementation Order

1. Wire `POST /api/v1/reports/excel`, `POST /api/v1/reports/audit`, and file-download streaming into `ReportsPage.tsx`, plus persistent report history.
2. Integrate Formula Error Group reviews & evidence snapshots into `ReportSnapshot` (PDF/Excel/JSON).
3. Replace `projectsDemoData.ts` with backend project registry and `project_id` scoping.
4. Clean up `Mock*` type imports in `FindingsPage.tsx` and `ReviewWorkbenchPage.tsx`.
