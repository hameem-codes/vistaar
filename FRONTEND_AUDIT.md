# Vistaar Frontend Audit

**Scope:** `frontend/` — 34 source files, 9,511 lines, 28 `.tsx`.
**Date:** 2026-12-04
**Verdict:** Type-safe and internally consistent in style, but not yet shippable. It has 4 features that are visibly present and functionally absent, a11y coverage of essentially zero, and no mechanical enforcement (no tests, no lint) which is *why* those bugs exist.

---

## 1. Baseline

| Check | Result |
|---|---|
| `tsc -b` typecheck | ✅ clean (exit 0) |
| `any` / `@ts-ignore` / non-null assertions in `src` | ✅ essentially none |
| Unused imports/vars | ✅ none (`noUnusedLocals` on) |
| Unit tests | ❌ 0 test files |
| Lint / a11y / hooks lint | ❌ no eslint, no config, no script |
| Design tokens | ❌ none — 1,112 hex literals, 60 unique |
| Accessibility | ❌ 12 `aria-label`, 2 `role=`, 0 `tabIndex`, 0 dialogs |
| Bundle | 372 KB JS + 41 KB CSS, **single chunk**, no code splitting |
| Fonts | Google Fonts CDN, render-blocking, no self-host/fallback |

Typecheck passing is real, but it is the only automated quality gate in the project. Everything below would have been caught by eslint + `jsx-a11y` + `react-hooks`.

---

## 2. Critical — features that appear to work and do not

### C1. Bulk selection in Documents is 100% dead
`DocumentsPage.tsx:127` `checkedPaths` is written 4× (`391, 629, 689`) and only ever **read to render the checkbox itself**. No batch menu, no bulk API call, no wiring to `reprocessDocument`. The "Select all" header checkbox, per-row checkboxes, and both toggle handlers are a complete UI surface with zero behavior. A reviewer checks boxes and nothing happens.

Compounding: `checkedPaths` is global, not filter-scoped (`toggleSelectAll:391`), and is never reset when category/search/filter state changes (`507-572`). Select 3 rows, change category, the stale paths stay invisibly checked, and "Select all" in the new view then marks every file in the project.

### C2. Review Workbench decisions say they aren't saved — they are
- `DecisionPanel.tsx:164-166` → *"Mock session state only — not persisted to backend."*
- `ManualCorrectionPanel.tsx:104` → *"Saved to local session state."*

Both are **false**. `ReviewWorkbenchPage.tsx:173-177` POSTs `submitFindingReview` and `:193-200` POSTs `submitManualCorrection`. This is an officer-facing compliance tool: telling the reviewer their decision isn't persisted destroys the audit trail it exists to provide. Additional false labels: `ManualCorrectionPanel.tsx:55` "Local Demo State", `:113` "Save Mock Correction", `:144` placeholder "(local mock state)".

### C3. Double-submit protection is a no-op
`DecisionPanel.tsx:72-75` sets `isSubmitting(true)`, calls `onConfirmDecision(...)`, then `setIsSubmitting(false)` — **all in one synchronous tick**, because the prop is typed `(d, r) => void`. The `disabled` at `:158` therefore never engages. `ManualCorrectionPanel.tsx:32-47` has no guard at all. Rapid double-click = two review records.

Related: `DecisionPanel.tsx:74` clears remarks before the async result. On failure (`ReviewWorkbenchPage.tsx:182`) the officer's justification is **gone**. `ManualCorrectionPanel.tsx:46` sets `savedNotice = true` before the POST resolves, so a failure displays a success message.

### C4. Projects page opens the wrong project's live data
`ProjectsPage.tsx:230, 459, 482` — all three "open" actions call `onOpenProject('overview')` regardless of *which* project was clicked. `App.tsx:71-79` renders one hardcoded global NH-753B bundle, so clicking "NH-275 DPR" shows **NH-753B's findings under NH-275's name**. Only disclosure is a 10px "Demo Data" badge. Nearby, `ReportsPage.tsx:375` renders a "Live Data" badge directly above hardcoded "NH-753B — GJ/MH Border to Netrang" copy (`:165, :429`).

### C5. Six permanently blank regions in the Workbench
The live→view-model mappers hardcode fields to empty:

| Hardcoded | Site | Effect |
|---|---|---|
| `comparisonRows: []` | `ReviewWorkbenchPage.tsx:59` | `ExtractedExpectedComparison` **always** renders an empty table; Evidence "Comparison" tab always empty |
| `structureType: ''`, `span: ''` | `:65-66` | `ManualCorrectionPanel` inputs always blank |
| `ruleClause: '—'` | `:62` | clause always "—" |
| `suggestedActions: []` | `FindingsPage.tsx:50` | bordered box with empty `<ul>` |
| `referencedPage: 1, totalPages: 1` | `:54-55` | pager stuck at `1/1`, prev/next disabled forever |
| `activity: []` | `:67` | never read by any component |

The evidence endpoint returns all of this; the mappers just don't map it.

---

## 3. Architecture

### 3.1 Nine pages, four different prop contracts
```
OverviewPage    data, loading, error, searchQuery, onRefresh, onNavigateTab
DocumentsPage   data, loading, error, onRefresh
ExtractionPage  data, onRefresh                    ← loading/error dropped
ValidationPage  data, onRefresh                    ← loading/error dropped
ReportsPage     data                               ← loading/error dropped, no refresh
FindingsPage / ReviewWorkbenchPage / SettingsPage / ProjectsPage   ← nothing
```
`App.tsx:32-33` holds `loading`/`error` state but only 2 of 9 pages consume it. During a backend outage, Overview shows the real error while Validation and Reports silently render "Rule metadata is currently unavailable." and "—" placeholders — indistinguishable from a genuinely empty registry. **Silent failure is inconsistent across the app.**

### 3.2 `App.tsx:101-121` is unreachable
All 9 `NavTabId` cases are explicitly handled above, so the "screen not yet implemented" fallback and its copy ("Per the current milestone scope, only the Overview tab has been implemented") can never render. The copy is also stale/false — 8 other tabs are implemented.

### 3.3 No router, no code splitting
Tab state is a `useState` in `App`; all 9 pages are statically imported (`App.tsx:5-13`) into one 372 KB chunk. No deep links, no back button, no per-route lazy loading, no `React.Suspense` boundary. Replacing with `react-router` + `lazy()` is the single largest structural win.

### 3.4 Giant single-component files
`DocumentsPage.tsx` (1181), `FormulaErrorGroupsPanel.tsx` (749), `ReportsPage.tsx` (725), `ProjectsPage.tsx` (661), `ValidationPage.tsx` (645), `SettingsPage.tsx` (575). Zero custom hooks in the entire app. Zero `React.memo` anywhere.

### 3.5 Replicated chrome (measured)
| Pattern | Copies |
|---|---|
| `bg-[#111317] border border-white/[0.08]` panel | **61 app-wide** |
| `border-[#22252A] bg-[#14161A]` rival card idiom | ~50 |
| Page header (eyebrow + h1 + subtitle) | 5 pages verbatim |
| Sub-tab bar (no `role="tab"`) | 4 pages |
| Banner + Dismiss | 8 copies, 3 visual variants |
| Key/value `flex justify-between` row | 9–14× |
| Primary CTA button class string | 7 near-identical |
| Severity/status colour map | duplicated across 4–6 files |

### 3.6 No shared primitives
Every page hand-rolls panel chrome, page headers, tabs, banners, empty states, loading skeletons, and `KeyValueRow`. No `ui/` component layer exists.

---

## 4. Data layer

### 4.1 No request cancellation anywhere
`AbortController` count across `src`: **0**. Every fetch goes through `fetchJson(url, init?)` which never passes a `signal`, and no caller constructs one. Consequences:
- `ExtractionPage.tsx:115-122` has no cancellation at all — a slow preview resolves into `setPreview` after `activeDoc` changed, showing a **wrong document's** preview.
- `FormulaErrorGroupsPanel` (`96-184`) uses bare `cancelled` booleans that only guard state after the response lands; each keystroke on `cellSearch` refires the groups query with no debounce.
- `ValidationPage.tsx:87-102` — stale responses can overwrite newer state.

### 4.2 `fetchJson` returns `res.json() as Promise<T>`
`api/vistaar.ts:178` — a cast, not validation. A 200 with a malformed body propagates silently as `T`. No runtime schema check, no shared response validation.

### 4.3 API-layer bypasses
- `FindingsPage.tsx:74` raw `fetch('/api/v1/workbench/findings?limit=200')` instead of `fetchWorkbenchFindings` — so the same URL exists in 3 places (`App.tsx:39` via `loadOverviewData`, `api/vistaar.ts:195`, and here), and FindingsPage loses the unified "Unable to reach the Vistaar backend service" message.
- `SettingsPage.tsx:105, 121` raw `fetch` for `/extraction/status` and `/demo/status` — both already loaded in `loadOverviewData`, creating a second source of truth for demo status.

### 4.4 `Promise.all` = single point of failure
`loadOverviewData` (`api/vistaar.ts:190-202`) fails wholesale if any one of 6 endpoints fails, even though the other 5 succeeded. No `allSettled` + partial render.

### 4.5 Pagination off-by-one
`FormulaErrorGroupsPanel.tsx:396` — when filtered to nothing, `offset=0, total=0` renders **"Showing 1–0 of 0"**. Same at `:599-600` for members. Members list is also not cleared on offset change (`164-184` never calls `setMembersPage(null)`), so stale cells remain visible during fetch.

### 4.6 Extraction list truncation silently disagrees with summary
`ExtractionPage.tsx:100` applies `.slice(0, 40)` **after** `.slice(0, 1)` for the ambiguous tab, so ambiguous records are capped at 1 and others at 40 — while the summary sidebar (`421-423`, from `fetchExtractionSummary`) shows the real totals, e.g. "18,000 BOQ items" above a list of 40.

### 4.7 Dead API exports
`fetchValidationRules` (`api/vistaar.ts:352`) and `updateFormulaGroupReview` (`:617`) — zero importers.

---

## 5. Accessibility

Measured across 28 `.tsx` files: **12** `aria-label`, **2** `role=`, **0** `tabIndex`, **3** `onKeyDown`, **0** `role="dialog"`/`aria-modal`.

| Severity | Issue | Sites |
|---|---|---|
| **High** | Every data table row is `<tr onClick>` with no `tabIndex`/`role`/`onKeyDown` — core selection is mouse-only | `DocumentsPage:692`, `FindingsTable:77-83`, `FormulaErrorGroupsPanel:364`, `ValidationPage:392` |
| **High** | No dialog semantics anywhere: fullscreen Evidence "modal", Projects create-project modal, and both drawers have no focus trap, no focus restore, no Escape | `EvidencePanel:33`, `ProjectsPage:556-693` |
| **High** | 4 tab strips without `role="tab"`/`aria-selected`/`aria-controls`, no arrow-key nav | Findings/Extraction/Documents/Validation/Reports/Settings/Projects |
| **High** | Icon-only buttons with no accessible name (prev/next pagers) | `EvidencePanel:88,99`, `DocumentsPage:996-1016`, `ExtractionPage:480-496` |
| **High** | Selects/inputs with no `<label>`/`htmlFor`/`aria-label` | `ValidationPage:319`, `SettingsPage` 6 sites, `ProjectsPage` all 8 modal inputs |
| Medium | `Ctrl K` rendered in the header but **no keyboard handler exists** — decorative | `Header.tsx:50-52` |
| Medium | "/" shortcut hint with no handler on 3 of 4 pages that show it | `FindingsFilters.tsx:50` |
| Medium | Banners/toasts have no `role="status"`/`aria-live` — async results announced to nothing | 8 pages |
| Medium | Decision options are buttons, not a radiogroup | `DecisionPanel:90-115` |
| Medium | `EvidencePanel:112` `setZoom(e.target.value as typeof zoom)` — unchecked cast |
| Low | No `scope="col"` on any `<th>`, no `<caption>`, no `aria-sort` (and no sorting implemented) | all 4 tables |
| Low | `index.css:48-52` styles `:indeterminate` but no component ever sets it — **dead CSS**; select-all boxes render unchecked at 3-of-8 selected | `DocumentsPage:627` |
| Low | `accent-[#E4F222]` dead under `appearance:none` | `FindingsTable:54,93` |
| Low | No `aria-hidden` on decorative lucide icons | all |

**Global search is a lie on 8 of 9 tabs.** `Header.tsx:43-52` feeds `searchQuery` into App state, but only `OverviewPage` reads it (`:13`, `:74-84`). `DocumentsPage`, `FindingsPage` and `ProjectsPage` each keep a *separate local* `searchQuery` with their own input. Typing in the header search silently does nothing on the other 8 tabs.

---

## 6. Performance

- **`OverviewPage.tsx` (487 lines) has zero `useMemo`.** Every render — including each keystroke of the global header search, which is App-level state — re-runs the findings filter, array copy + `.sort()`, `.map().sort()` over extraction status, and the activity `.reduce()` (`73-129`).
- **26 of 34 files contain no `useMemo`/`useCallback`**; 0 `React.memo` app-wide.
- **`ReviewWorkbenchPage.tsx:239-242` derived-object-in-render.** `findingWithEvidence` is a new object identity on every render and is passed to `EvidencePanel`, whose `useEffect(..., [finding])` (`EvidencePanel:23-25`) therefore fires on **every parent re-render**, silently resetting the officer's page whenever toast/audit/tab state changes.
- **`DocumentsPage.tsx:417-421`** — `const samples = previewData?.samples ?? []` is outside `useMemo`, so it's a fresh array each render, defeating the `excelSheets` memo that depends on it; it re-runs on every search keystroke.
- **`ExtractionPage.tsx:152-167`** `JSON.stringify(r.content)` per record per keystroke — O(n·size) on each character, no debounce.
- No virtualization anywhere. Documents table renders all N rows (a full NHAI package is 100–1,000 files).
- `FormulaErrorGroupsPanel.tsx:69-73` `setTimeout` in a copy handler is never stored or cleared — two rapid copies race, and unmounting within 2s leaves a dangling timer.
- `ReviewWorkbenchPage.tsx:93-96` `showToast` timer leak — two rapid toasts prematurely null the first.

---

## 7. State-management bugs

- **`FindingsPage.tsx:181-187`** `handleConfirmFinding` never reads `selectedIds` — the button advertises "Confirm Finding (5)" (`FindingsHeader:35`) but acts on `activeFinding?.id`. With no active finding it silently no-ops.
- Selection never invalidated: not on filter change, reload, or row disappearance.
- `FindingsPage.tsx:146-147` `activeFinding` searches the **unfiltered** array, so the details panel can show a row absent from the table.
- `FindingsPage.tsx:46` maps anything ≠ `'confirmed'` to `'Unverified'`, though the API type is `'confirmed' | 'unverified' | 'skipped'` (`api:53`) — skipped checks inflate the Unverified count and tab.
- `mapSeverity` collapses `high` and `medium` to `'Major'` (`FindingsPage:13`, `ReviewWorkbench:30`) — the Major filter cannot distinguish them.
- `deriveCategory` (`FindingsPage:20-25`) tests `BOQ`/`IRC` but real IDs are `BQ001`/`IRC001` — live BOQ findings land in the wrong check category.
- `ExtractionPage` fetches summary keyed on `[data]` — refetches on every unrelated `onRefresh()`.
- `ValidationPage.tsx:139-143` stores derived `selectedRuleId` in an effect (extra render cycle, classic anti-pattern).
- `ProjectsPage.tsx:129-149` `handleCreateProject` has no duplicate-ID check; creating "NH-753B" yields two rows with the same React `key`.
- `ReportsPage.tsx:202-207` — "Excel" format emits a `.csv` with `text/csv` MIME. The label lies in a reporting tool.
- `ReportsPage.tsx:118-127` — `URL.revokeObjectURL` fires synchronously after `a.click()` and the anchor is never appended to the DOM; Firefox cancels the download.
- `ReportsPage.tsx:83-88` — `includeSelected`/`includeDecisions`/`includeAudit` are read by their checkboxes but **never referenced in any generation payload**. Three user-facing toggles that do nothing.
- `SettingsPage.tsx:152-168` — `setSaving` wraps a synchronous `localStorage.setItem`; React batches, so "Saving..." (`:235`) can never paint. Fake pending UI.
- `ProjectsPage.tsx:312-320` — changing sort doesn't reset `page`.
- ReviewWorkspace audit log is fetched only on finding change (`ReviewWorkbench:136-150`) and never after a successful submit → Activity tab is stale.
- `ManualCorrectionPanel.tsx:24-30` same props→state-in-effect anti-pattern.

---

## 8. Design system

**There is no design system.** `index.css` is 58 lines of raw base CSS with no `@theme` block and no `tailwind.config.*` (Tailwind v4 is CSS-first and unconfigured).

Measured:
- **1,112** hex color literals, **60 unique** values
- **412** arbitrary `text-[Npx]` values, spanning **17 distinct font sizes** (`9.5, 10, 10.5, 11, 11.5, 12, 12.5, 13, 13.5, 14, 14.5, 15, 16, 17, 20, 22, 28px`)
- **9 competing border treatments** within one file: `border-white/[0.05|0.06|0.07|0.08|0.1|0.2]` plus literal `border-[#334155]`/`border-[#522428]`/`border-[#1E4631]`
- **Two colour systems coexist**: most files use raw hex; `DecisionPanel.tsx:24-42` and `AuditHistoryPanel.tsx:32-51` use the Tailwind palette (`emerald-500/40`, `zinc-*`)
- Brand accent `#E4F222` hardcoded ~20× in components *and again* in `index.css:38,44,50` — no single source
- Hardcoded `"NH-753B · "` eyebrow in 4 files — no shared constant

**Semantic palette bug from the duplication:** "critical red" is `#E57373` in `FindingSeverityBadge:6`/`OverviewPage:33`/`EvidencePanel:181` but `#FCA5A5` in `FindingsPage:216`/`DocumentsPage:566,763`. Worse, `ExtractedExpectedComparison.tsx:27-37` distinguishes Match/Missing/Mismatch (3 states) but `EvidencePanel.tsx:177-185` only does `Match ? green : red` — **Missing and Mismatch are visually indistinguishable** in the Evidence comparison tab.

Radius, spacing and heading treatment all drift: `text-[28px]` vs `text-2xl`; `rounded-xl`/`lg`/`md`/`rounded` mixed; 4 different "empty state" paddings (`py-12`, `py-14`, `py-10`); `py-3.5` off-scale throughout the Documents table.

---

## 9. Dead code

| Item | Size | Note |
|---|---|---|
| `INITIAL_MOCK_FINDINGS` (`findingsMockData.ts:23`) | ~176 lines | **0 importers** |
| `INITIAL_REVIEW_FINDINGS` (`reviewMockData.ts:52`) | ~246 lines | **0 importers** |
| `MockReviewFinding.activity` | — | hardcoded `[]`, never consumed by any component |
| `App.tsx:101-121` | 20 lines | unreachable branch |
| `fetchValidationRules`, `updateFormulaGroupReview` | — | 0 importers |
| `ReportsPage.tsx:146` `?? 'NH-753B_Report.pdf'` | — | unreachable |
| `ExtractionPage.tsx:46-48` `viewerMode: 'excel'` | — | never rendered |
| `index.css:48-52` `:indeterminate` | — | never set |
| `FindingsTable.tsx:54,93` `accent-[#E4F222]` | — | dead under `appearance:none` |
| `EvidencePanel.tsx:20,27-28` `'Fit'` zoom | — | no fit behaviour |
| `FindingDetailsPanel.tsx:4-9` `Link2`/`ExternalLink`/`MoreHorizontal` | — | rendered with no handler |
| `SettingsPage.tsx:34,37` `confidenceThreshold`/`requireEvidenceForReject` | — | persisted to localStorage, never read |

**~420 lines of dead mock data.** Note the naming is inverted: the *types* are called `MockFinding`/`MockReviewFinding` but carry **real** API records (`FindingsPage:74-79`, `ReviewWorkbench:102-103`). A live evidence array is stored in a field literally named `mockDocumentExcerpt` (`ReviewWorkbenchPage:56-58`). This naming confusion is the direct root cause of C2 — the "Mock session state" copy.

---

## 10. Tooling gaps

- **0 tests.** No vitest/jest, no config, no `*.test.*`/`*.spec.*`.
- **0 lint.** No eslint, no `jsx-a11y`, no `react-hooks`, no prettier. `package.json` has no `lint`/`test` script — only `dev`/`build`/`preview`.
- `tsconfig.json` is strict with `noUnusedLocals`/`noUnusedParameters` — good, and the only reason the codebase is as clean as it is.
- No CI config in `frontend/`.
- `frontend/dist/` and `frontend/tsconfig.tsbuildinfo` exist locally and are correctly gitignored — no action needed.

---

## 11. Prioritized change plan

### Wave 1 — Correctness & trust (do first, blocks any demo)
1. **Fix the false-mock copy** (C2) — 6 strings, highest risk-to-effort ratio in the whole audit.
2. **Make bulk selection real or remove it** (C1) — scoping it to the current filter and wiring `reprocessDocument`, or deleting the UI.
3. **Fix double-submit + remarks loss** (C3) — await the promise before clearing/resetting; add a guard to `ManualCorrectionPanel`.
4. **Fix project identity** (C4) — make `onOpenProject` carry a project id; either load it or clearly gate the page as demo-only.
5. **Map the hardcoded-empty fields** (C5) from `/evidence` — restores 6 blank regions.

### Wave 2 — Resilience
6. Add `AbortController` to `fetchJson` and thread it through every caller; debounce the search inputs.
7. Add `error`/`retry` states to ExtractionPage (2 of 3 sources) and Validation/Reports.
8. `Promise.allSettled` in `loadOverviewData` so one dead endpoint doesn't blank the dashboard.
9. Fix pagination "1–0 of 0", members clearing, and the Extraction slice-before-limit truncation.

### Wave 3 — Structure
10. Introduce a design-token layer (`@theme` in `index.css`) and retire the 1,112 hex literals progressively.
11. Extract `ui/` primitives: `Panel`, `PageHeader`, `Tabs` (with real tab semantics), `Banner`, `KeyValueRow`, `SeverityBadge`, `DataTable`.
12. Add routing + `React.lazy` code splitting; delete the unreachable App fallback.
13. Rename `Mock*` view-model types to `Finding*`/`Review*`; delete the 420 lines of dead mock data.
14. Lift shared state (findings list, selection, filters, `searchQuery`) out of duplicated page-local state.

### Wave 4 — A11y & perf
15. Add eslint + `jsx-a11y` + `react-hooks` and enforce it — this mechanically prevents recurrence of ~15 findings above.
16. Keyboard access for all clickable table rows; Escape + focus trap + focus restore for every drawer/modal.
17. `useMemo` in `OverviewPage`; fix the `findingWithEvidence` identity bug; virtualize the documents table.

### Wave 5 — Tooling
18. Add vitest and tests for the mappers, pagination math, and filter logic (the pure functions where all the real bugs live).

---

## Appendix — strongest arguments for the first change

If only three things get fixed, fix these, in this order:
1. **`DecisionPanel`/`ManualCorrectionPanel` "mock session state" copy** — it actively misleads an officer about whether their compliance decision was saved. 6 string edits.
2. **Keyboard-inaccessible tables** — 4 tables, ~1 line each (`tabIndex={0}` + `onKeyDown`). Blocks all keyboard users from the core workflow.
3. **Bulk selection dead code** — either ~20 lines to make real or ~40 lines to delete. Left as-is it is a UI that promises an impossible interaction.