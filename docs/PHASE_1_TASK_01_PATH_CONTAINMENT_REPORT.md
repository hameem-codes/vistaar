# Phase 1, Task 01: Cross-Platform Path Containment Fix Report

**Date:** 2026-12-05  
**Scope:** Fix platform-specific absolute-path handling in `backend/api/routes/inventory.py` (`_safe_resolve_file`).

---

## 1. Root Cause

In `backend/api/routes/inventory.py:26`, `_safe_resolve_file` previously executed:
```python
clean = relative_path.replace("\\", "/").lstrip("/")
```
On **Windows**, `C:\tmp\outside.pdf` normalized to `C:/tmp/outside.pdf`, which was not affected by `.lstrip("/")`, so `(base_dir / sub).resolve()` discarded `base_dir` and failed `target.is_relative_to(base_dir)` with **HTTP 400**.  
On **Linux/POSIX**, `/tmp/.../outside.pdf` had its leading `/` stripped by `.lstrip("/")`, turning an absolute POSIX path into a relative path `tmp/.../outside.pdf`. Joining it to `base_dir` produced a path inside `base_dir` (`target.is_relative_to(base_dir)` was `True`), which then hit `not target.exists()` and returned **HTTP 404** instead of **HTTP 400**.

---

## 2. Exact Implementation Change

Updated `_safe_resolve_file` in `backend/api/routes/inventory.py` (lines 21–48):
- Replaced `.lstrip("/")` with `normalized = relative_path.strip().replace("\\", "/")`.
- Added explicit pre-resolution rejection (HTTP `400`) for:
  - POSIX absolute paths and UNC paths (`normalized.startswith("/")`, covering `/...`, `//server/share`, `\\server\share`).
  - Windows drive-qualified paths (`len(normalized) >= 2 and normalized[0].isalpha() and normalized[1] == ":"`, covering `C:\...` and `C:/...` on both Windows and Linux).
- Preserved `uploads/` routing, `target.is_relative_to(base_dir)` containment check (HTTP `400` for `../`, backslash traversal, sibling-prefix escapes, and symlinks), and HTTP `404` for valid relative paths that do not exist.

---

## 3. Files Modified

1. `backend/api/routes/inventory.py` (`_safe_resolve_file`)
2. `tests/test_inventory.py` (`test_safe_resolve_file_rejects_sibling_prefix_and_traversal_and_absolute`)
3. `docs/PHASE_1_TASK_01_PATH_CONTAINMENT_REPORT.md` (this report)

---

## 4. Tests Added

Extended `test_safe_resolve_file_rejects_sibling_prefix_and_traversal_and_absolute` in `tests/test_inventory.py` to deterministically test:
- `../` traversal, `..\` backslash traversal, mixed-separator traversal (`uploads/..\../outside.pdf`), and sibling-prefix escapes (`../Datasets_secret/secret.pdf`, `uploads/../uploads_backup/secret.pdf`) → HTTP `400`
- POSIX absolute path (`/tmp/outside.pdf`) → HTTP `400`
- Windows drive-qualified absolute paths (`C:\outside.pdf`, `C:/outside.pdf`) → HTTP `400`
- Windows UNC paths (`\\server\share\outside.pdf`, `//server/share/outside.pdf`) → HTTP `400`
- Valid missing relative path (`missing_document.pdf`) → HTTP `404`

---

## 5. Test Results & Operating Systems Tested

- **Operating System Tested:** Windows 11 (`win32`, Python 3.12.14, `.venv`).
- `.\.venv\Scripts\python.exe -m pytest tests/test_inventory.py -v`: **Exit 0** — `5 passed, 1 skipped in 0.91s` (`test_safe_resolve_file_rejects_symlink_escaping_base_dir` skipped on Windows due to symlink privilege).
- `.\.venv\Scripts\python.exe -m pytest -q`: **Exit 0** — `129 passed, 1 skipped, 2 warnings`.
- **Remaining Limitation:** Linux/POSIX execution was **not** run in this Windows-only environment; therefore, Linux verification is pending execution on a Linux host/CI runner.
