# Full PRD Completion Master Plan — Vistaar

**Prepared:** 2026-12-05  
**Role:** Principal Software Architect & Independent Code Auditor  
**Target:** 100% implementation and verification of PRD v3 (F1–F18, F1a, NFRs, Accuracy & Evaluation, Deliverables) and Review v2 recommendations.

---

## 1. Executive Summary

Vistaar has a working vertical slice (129 passing backend tests, clean TypeScript/Vite build, 10 YAML rule configs, SQLite workbench persistence, and PDF/Excel/JSON exports). However, **significant gaps remain** before 100% PRD v3 and Review v2 compliance:
- `benchmarks/run_benchmark.py` currently **fails** with HTTP `404` on `/api/v1/workbench/findings/BQ001_boq_278/evidence`.
- Per-fact confidence gating (`min_input_confidence` is `None` in all 10 YAML files) and native PDF bounding-box highlighting in the Evidence Viewer are not yet wired.
- Entity matching uses a `25 m` window (PRD specifies `50 m`) and lacks numeric `match_score`, fuzzy name matching, chainage-conflict findings, and an entity-centric UI view.
- Accuracy & evaluation deliverables (blind seeded benchmark, hand-labelled extraction subset, real-discrepancy set) and documentation (Concept Note, Accuracy & Limitations, updated `README.md`) are not yet complete.

---

## 2. Verified Repository Baseline

- **Repo:** `c:\Users\matee\OneDrive\Desktop\Vistaar` (`main` @ `23f2376`)
- **Backend:** 129 passed, 1 skipped (`pytest -q`); 7/7 reporting/export tests passed.
- **Frontend:** `tsc --noEmit` exit 0; `npm run build` exit 0.
- **Benchmark:** `benchmarks/run_benchmark.py` exit 1 (`404` on `BQ001_boq_278/evidence`).
- **Detailed baseline:** See [PHASE_0_BASELINE_AUDIT.md](file:///c:/Users/matee/OneDrive/Desktop/Vistaar/docs/PHASE_0_BASELINE_AUDIT.md).
- **Full traceability matrix:** See [FULL_PRD_TRACEABILITY.csv](file:///c:/Users/matee/OneDrive/Desktop/Vistaar/docs/FULL_PRD_TRACEABILITY.csv).

---

## 3. Phased Execution Roadmap (Phases 0–9)

### Phase 0 — Baseline and Traceability (COMPLETE)
- Establish repository, test, and safety baseline; investigate Linux path-containment bug; produce `PHASE_0_BASELINE_AUDIT.md`, `FULL_PRD_TRACEABILITY.csv`, and `FULL_PRD_COMPLETION_MASTER_PLAN.md`.

### Phase 1 — Extraction, Provenance & Confidence (Est. 1–1.5 days)
- **Dev 1 (Backend):**
  - Fix `_safe_resolve_file` in `backend/api/routes/inventory.py` to reject leading `/` and absolute POSIX paths with HTTP `400`.
  - Propagate `extraction_method`, `tool_version`, `doc_version_hash`, and native PDF bounding boxes (`PyMuPDF`) to all `Fact` records.
  - Populate composite confidence (`0.95` native, `<=0.85` OCR) and enforce `0.80` threshold.

### Phase 2 — Matching & Entity-Centric Model (Est. 1.5 days)
- **Dev 1 (Backend):**
  - Update `backend/matching/matcher.py` default `chainage_tolerance_m` from `25` to `50`.
  - Add numeric `match_score`, fuzzy name matching, and explicit chainage-conflict findings.
  - Expose entity-centric multi-source node API (all source values side by side).
- **Dev 2 (Frontend, parallel):**
  - Build Entity-Centric View and separate Ambiguous Links tab.

### Phase 3 — Validation Rules & Engineering Correctness (Est. 1.5 days)
- **Dev 1 (Backend):**
  - Populate `min_input_confidence: 0.80` and `verification_status` in all 10 `backend/validation/rule_configs/*.yaml` files.
  - Fix `CP001.yaml` severity to `Advisory` and `BQ003.yaml` severity to `Major`.
  - Implement quantified severity rubric + primary-parameter `Critical` escalation (`XD001`) + specific `severity_rationale` citing rubric lines.
  - Complete `BQ003` handling and surface Excel formula errors as validation findings.
  - Add Expert rule-edit/approval API endpoints (`F10`/`F17`).
- **Independent Teammate:** Verify `IRC001` clause text, edition, and sign-off.

### Phase 4 — Officer Workbench & Evidence (Est. 1.5–2 days)
- **Dev 2 (Frontend):**
  - Implement side-by-side highlighted PDF Evidence Viewer (using bounding boxes or `PyMuPDF` `search_for` rects) + `"page-level evidence"` fallback label.
  - Display `"Machine-generated, pending officer review"` label on findings table, detail panel, and exports.
  - Rename `Reviewer` role to `Expert` in `SettingsPage.tsx` and wire Expert rule-approval UI.

### Phase 5 — Coverage, Skipped Facts & Reporting (Est. 1 day)
- **Dev 1 (Backend) & Dev 2 (Frontend) in parallel:**
  - Implement checked-vs-skipped facts/links counter (`F18`) across Overview, Validation, and PDF/Excel/JSON exports.
  - Fix `benchmarks/run_benchmark.py` 404 on `BQ001_boq_278/evidence`.

### Phase 6 — Accuracy & Evaluation (Est. 1–1.5 days)
- **Independent Teammate + Dev 1:**
  - Create blind seeded benchmark on isolated copies (30–40 errors including hard seeds).
  - Create hand-labelled real extraction subset (30–50 facts) and real-discrepancy set.
  - Measure and record per-rule precision, recall, false-positive rate, and extraction accuracy.

### Phase 7 — Documentation & Demo Deliverables (Est. 1 day)
- **Dev 1 + Dev 2:**
  - Write Concept Note, Accuracy & Limitations documentation, and update `README.md`.
  - Save sample outputs (PDF/Excel/JSON) and verify live + cached (`F16`) demo script.

### Phase 8 — Remaining Product & Advanced Capabilities (Est. 2–3 days)
- **Dev 1 (Backend):**
  - `F12`: Additional completeness checks beyond `CP001`.
  - `F14`: Local LLM provider (e.g., Ollama) + offline behavior verification.
  - `F13`: Drawing/GAD title-block extraction (P2).
  - Cost-estimate benchmarking against Schedule of Rates (SoR) and Hindi/handwriting evaluation.
  - Authentication & reviewer identity hardening.

### Phase 9 — Independent Acceptance & Closure (Est. 0.5–1 day)
- **Independent Auditor:** Full regression suite (`pytest`, `tsc`, `vite build`, `run_benchmark.py`, Playwright E2E), export verification, and sign-off against `FULL_PRD_TRACEABILITY.csv`.

---

## 4. Risk Register

| Risk | Impact | Mitigation |
|---|---|---|
| **External LLM data leak** | High (hackathon rule breach) | Keep Gemini disabled by default; add local LLM option; document local-only processing. |
| **Benchmark 404 regression** | High (demo/eval blocker) | Fix `run_benchmark.py` finding ID / evidence endpoint in Phase 5. |
| **Linux path-containment 404** | Medium (CI/Linux failure) | Fix `_safe_resolve_file` in Phase 1. |
| **Scope creep on P2 items** | Medium | Gate P2 items (`F13`, SoR, Hindi) into Phase 8 after P0/P1 acceptance. |
