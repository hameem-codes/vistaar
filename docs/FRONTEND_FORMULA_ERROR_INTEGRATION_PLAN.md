# Frontend Formula Error Integration Plan (Task 04A)

## 1. Current Frontend Architecture
- **Stack**: React + TypeScript + Tailwind CSS (`frontend/src/`), single-shell layout (`Sidebar.tsx`, `Header.tsx`, `App.tsx`) with tab-based routing (`activeTab`).
- **API Client**: `frontend/src/api/vistaar.ts` (`fetchJson` helper using `/api/v1/*` proxy to FastAPI `:8000`).

## 2. Page-by-Page Integration Map
| Page | Current Data Source | Formula-Error API Integration Needed? |
|---|---|---|
| **Overview** | `OverviewDataBundle` (`/inventory`, `/workbench/dashboard`, `/workbench/findings`, `/validation/rules`, `/demo/status`, `/extraction/status`) | Optional compact summary card (`GET /api/v1/formula-errors/summary`) |
| **Documents** | `/inventory`, `/inventory/file`, `/inventory/uploads`, `/extraction/preview` | None |
| **Extraction** | `/extraction/summary`, `/extraction/records` (`Errors` tab) | Primary target: replace flat `formula_error` list in `Errors` tab with grouped view (`/formula-errors/groups`, `/groups/{id}`, `/groups/{id}/members`) |
| **Validation** | `/validation/rules`, `/validation/latest`, `/validation/run` | None (keep rule validation separate from spreadsheet formula errors) |
| **Findings** | `/workbench/findings` | None (keep officer findings separate from structural formula groups) |
| **Review Workbench** | `/workbench/findings/*` | Optional read-only dependency context if a finding references a formula-error cell |
| **Reports** | `OverviewDataBundle`, `/reports/pdf` | Optional formula-error summary count in preview |
| **Settings** | Local React state (`INITIAL_SETTINGS`) | None |
| **Projects** | Demo adapter (`INITIAL_DEMO_PROJECTS`) | None |

## 3. TypeScript Contracts (to add to `frontend/src/api/vistaar.ts`)
- `FormulaErrorGroupSummary` (`group_id`, `group_type`, `group_size`, `root_candidate_count`, `dependency_member_count`, `workbooks`, `worksheets`, `error_types`, `confidence_label`, `evidence_summary`, `limitations`, `has_cycles`)
- `RootCandidate`, `DependencyMember`, `DependencyEdge` (`runtime_propagation_verified: boolean`), `FormulaErrorGroupDetail`, `FormulaErrorGroupsListResponse`, `FormulaErrorMembersResponse`
- `FormulaErrorSummary` (`total_input_records`, `unique_records_grouped`, `duplicates_removed`, `total_groups`, `total_root_candidates`, `total_dependency_members`, `total_standalone_errors`, `total_unresolved_records`, `total_cyclic_groups`, `largest_group_size`)

## 4. API Client Methods (to add to `frontend/src/api/vistaar.ts`)
- `fetchFormulaErrorSummary()` -> `GET /api/v1/formula-errors/summary`
- `fetchFormulaErrorGroups(params)` -> `GET /api/v1/formula-errors/groups`
- `fetchFormulaErrorGroupDetail(groupId)` -> `GET /api/v1/formula-errors/groups/{group_id}`
- `fetchFormulaErrorGroupMembers(groupId, limit, offset)` -> `GET /api/v1/formula-errors/groups/{group_id}/members`

## 5. Implementation Sequence & States
1. Add TypeScript interfaces + 4 `fetchJson` functions to `frontend/src/api/vistaar.ts`.
2. Add grouped view to `ExtractionPage.tsx` (`Errors` tab) with loading skeleton, `404` missing-artifact empty state, retryable error banner, and paginated `members` drawer/panel for large groups (`181` cells).
3. Add optional summary metric to `OverviewPage.tsx` without redesigning the layout.
