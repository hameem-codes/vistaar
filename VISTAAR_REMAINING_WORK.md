# Vistaar — Remaining Work (Prioritized)

## P0 — Must Fix Before Final Production Submission
1. **Live Browser End-to-End Smoke Run**: Start Chrome with remote debugging, Uvicorn, and Vite to visually verify `Review Workbench` persistence across backend restart and mobile/desktop responsive viewports (`1920×1080`, `1600×900`, `1366×768`, `375×812`).

## P1 — Important Improvements
2. **BQ003 Crosswalk**: Build a normalized BOQ-to-Schedule quantity crosswalk so `BQ003` can execute instead of skipping.
3. **IRC:SP:84-2019 Independent Verification**: Attach the authoritative IRC:SP:84-2019 standard text for clause-level verification beyond DPR Schedule B/D citations.
4. **Persistent Document Uploads**: Persist uploaded DPR files on the backend rather than session-staging them.

## P2 — Optional Enhancements
5. **Backend Persistence for Projects & Settings**: Add multi-project CRUD and settings persistence endpoints.
6. **Backend Report History Storage**: Persist generated report metadata on the backend for cross-session `Report History`.
