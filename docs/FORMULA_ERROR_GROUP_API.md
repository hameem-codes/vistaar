# Formula Error Group API (Task 03C)

## Endpoints
- `GET /api/v1/formula-errors/summary` — Returns `formula_error_group_summary.json`.
- `GET /api/v1/formula-errors/groups` — Paginated (`limit`, `offset`) and filterable (`workbook`, `worksheet`, `group_type`, `error_type`, `confidence_label`, `cell_search`).
- `GET /api/v1/formula-errors/groups/{group_id}` — Returns `FormulaErrorGroupDetail` with `root_candidates`, `dependency_members`, and `dependency_edges` (`runtime_propagation_verified: false`).
- `GET /api/v1/formula-errors/groups/{group_id}/members` — Paginated member list for large groups.

## Limitations
- Static dependency graph only; `runtime_propagation_verified` is always `false`.
- Returns `404` when audit artifacts are missing and `500` when malformed.


## Officer Review & Evidence Traceability (Tasks 04G–04P)

### Endpoints
- `GET /api/v1/formula-errors/reviews/summary`: Returns aggregate review counts (`total_groups`, `pending_review`, `reviewed`, and per-decision counts `confirmed_issue`, `not_an_issue`, `needs_clarification`, `deferred`).
- `GET /api/v1/formula-errors/groups/{group_id}/reviews`: Returns persisted review records (`reviews`) and append-only decision history (`history`) for `group_id`.
- `POST /api/v1/formula-errors/groups/{group_id}/reviews`: Creates a new review record, appends a history entry, and captures an immutable `evidence_snapshot`.
- `PATCH /api/v1/formula-errors/reviews/{review_id}`: Updates `decision`, `notes`, and/or `reviewer`, appends a history entry, and preserves the original `evidence_snapshot`.

### Review Decision Lifecycle
- Supported decisions: `confirmed_issue`, `not_an_issue`, `needs_clarification`, `deferred`.
- Dashboard invariants:
  - `pending_review + reviewed == total_groups`
  - `confirmed_issue + not_an_issue + needs_clarification + deferred == reviewed`
  - Each group contributes at most once (latest decision) to current dashboard counts; historical events do not inflate counts.

### SQLite Persistence & Migration
- Stored in SQLite (`formula_group_reviews` and `formula_group_review_history` tables) under `processed_data_dir`.
- Schema migration adds `evidence_snapshot` (`TEXT` JSON) to `formula_group_reviews` if not present.

### Evidence Snapshot Schema & Bounds
- Captured at `POST` review creation time from `formula_error_groups.json`:
  - `group_id`, `group_type`, `member_count`, `workbooks`, `worksheets`, `error_types`
  - `root_candidates` (capped at 10), `dependency_members` (capped at 10), `dependency_edges` (capped at 20)
  - `is_partial` (`true` when any of the 10/10/20 bounds is exceeded)

### Evidence Comparison & Unavailable Semantics
- On `GET /groups/{group_id}/reviews`, `evidence_snapshot` is compared against the current group artifact:
  - `evidence_changed: false` (`evidence_diff_fields: []`) when current evidence matches the snapshot.
  - `evidence_changed: true` with `evidence_diff_fields` listing changed keys when current evidence differs.
  - `evidence_changed: null` (`evidence_diff_fields: []`) when the current group artifact is unavailable (`404`), preserving the immutable historical snapshot without falsely reporting a change.

### Known Limitations
- Authentication, RBAC, and verified reviewer identity are not implemented (`reviewer` is optional and never fabricated).
- Snapshots are bounded (10 roots, 10 dependency members, 20 edges) rather than full workbook archival.
