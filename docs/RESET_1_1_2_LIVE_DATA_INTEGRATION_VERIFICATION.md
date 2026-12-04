# VISTAAR — RESET-1.1.2: Frontend Live Data Integration Verification

**Date:** 2026-12-05  
**Mode:** Read-only inspection  
**TypeScript Check:** `cd frontend; npx tsc --noEmit` -> Exit code `0` (0 errors)  
**Browser Verification:** **NOT VERIFIABLE** in this headless CLI session.

---

## 1. Live vs Mock Data Source Per Page

| Page | Data Source | Notes |
|---|---|---|
| `OverviewPage.tsx` | Live (`/api/v1/*`) | Fetches `OverviewDataBundle` via `../api/vistaar` |
| `DocumentsPage.tsx` | Live (`/api/v1/inventory/*`) | Live document list & metadata |
| `ExtractionPage.tsx` | Live (`/api/v1/extraction/*`, `/formula-errors/*`) | Live extraction & formula-error viewer |
| `ValidationPage.tsx` | Live (`/api/v1/validation/*`) | Live rule summaries & standards metadata |
| `FindingsPage.tsx` | Live (`/api/v1/workbench/findings`) + `MockFinding` adapter | Maps backend findings into `MockFinding` |
| `ReviewWorkbenchPage.tsx` | Live (`/api/v1/workbench/*`) + `MockReviewFinding` adapter | Live review actions (`accept`/`reject`/`investigate`) |
| `ReportsPage.tsx` | Partial Live | Wires `POST /api/v1/reports/pdf`; `excel` & `audit` endpoints not wired |
| `SettingsPage.tsx` | Partial Live | Demo status/reset wired; local UI preferences |
| `ProjectsPage.tsx` | Static Demo (`projectsDemoData.ts`) | No backend `project_id` scoping |

---

## 2. Review-Label & Confirmed/Unverified Trace

- **Backend API:** `ValidationFinding.review_label` returns `"Machine-generated, pending officer review"`.
- **Frontend:** `MockFinding.reviewLabel?: string` is declared, but detail drawers in `FindingsPage.tsx` and `ReviewWorkbenchPage.tsx` do not yet render `reviewLabel` directly.
- **Confirmed vs Unverified:** Backend `ValidationRunReport` separates `confirmed_findings` and `unverified_findings`; skipped rules (`BQ003`) emit `0` findings.
