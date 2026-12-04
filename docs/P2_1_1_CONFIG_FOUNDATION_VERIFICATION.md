# VISTAAR — P2.1.1: Configuration Foundation Verification

**Date:** 2026-12-05  
**Verdict:** **PASS** — P2.1 Rules-as-Data foundation and `CH001` migration are verified, with deterministic SHA-256 config fingerprinting and `enabled: false` skip semantics tested.

---

## 1. CH001 Configuration Behavior

- `Ch001ChainageGapsRule` reads `tolerance_m`, `metadata`, `enabled`, and `suggested_action` exclusively from `RuleConfig` (`backend/validation/rule_configs/CH001.yaml`).
- No hardcoded tolerance remains in `Ch001ChainageGapsRule`; missing or malformed YAML raises `RuleConfigError` loudly.
- Default `1.0` m behavior is preserved; changing `tolerance.value` in `RuleConfig` changes rule output without modifying Python code.

---

## 2. Enabled / Disabled Semantics

- `enabled: true`: `CH001` executes normally.
- `enabled: false`: `Ch001ChainageGapsRule.evaluate()` returns `RuleExecutionResult(status="skipped", skip_reason="Rule disabled in configuration.")`, distinguishing it from `"executed"` (0 findings) and missing-input skips.

---

## 3. Configuration Content Fingerprinting

- `compute_config_sha256(cfg)` (`backend/validation/config_loader.py`) serializes `cfg.model_dump(mode="json")` with `sort_keys=True, separators=(",", ":")` and computes a 64-char SHA-256 hex digest.
- `RuleExecutionSummary.config_sha256` records the digest for `CH001` (`yaml:1.0.0`) and `None` for `CH002–IRC001` (`python_metadata`).
- **Limitation:** Storing the SHA-256 hash establishes config identity when the YAML file is available, but does not embed a full immutable config snapshot in `ValidationRunReport`.

---

## 4. Exact Test Results

- **Command:** `.venv\Scripts\pytest.exe -q`
- **Exit Code:** `0`
- **Result:** **126 passed, 1 skipped, 2 warnings in 26.32s**

---

## 5. Files Modified

- `backend/validation/config_loader.py` (`compute_config_sha256`)
- `backend/validation/models.py` (`RuleExecutionSummary.config_sha256`)
- `backend/validation/engine.py` (populates `config_sha256`)
- `tests/test_rule_config_loader.py` (added `enabled: false`, `compute_config_sha256`, and `config_sha256` report tests)
