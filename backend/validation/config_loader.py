"""Strict Pydantic v2 schema and YAML loader for Rules-as-Data (F10)."""

from __future__ import annotations

from datetime import date
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
import yaml

from backend.validation.models import Severity

DEFAULT_RULE_CONFIGS_DIR = Path(__file__).resolve().parent / "rule_configs"

_RULE_ID_RE = re.compile(r"^[A-Z]{2,5}\d{3}$")
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


class RuleConfigError(ValueError):
    """Raised when a rule YAML configuration is missing, malformed, or invalid."""


class ToleranceConfig(BaseModel):
    """Tolerance specification for a validation rule."""

    model_config = ConfigDict(extra="forbid")

    value: float = Field(ge=0.0)
    unit: str = Field(min_length=1)
    mode: Literal["absolute", "relative", "max_of"] = "absolute"
    relative_pct: float | None = Field(default=None, ge=0.0, le=100.0)


class ClauseCitationConfig(BaseModel):
    """Standard/code clause citation metadata."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1)
    edition: str | None = None
    clause_number: str | None = None
    verification_status: str = "Not recorded"


class ApprovalConfig(BaseModel):
    """Expert approval metadata for a rule configuration."""

    model_config = ConfigDict(extra="forbid")

    approved_by: str | None = None
    effective_date: date | None = None


class RuleConfig(BaseModel):
    """Strict schema for a YAML-defined validation rule configuration."""

    model_config = ConfigDict(extra="forbid")

    rule_id: str
    version: str
    enabled: bool = True
    rule_name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    default_severity: Severity
    applicable_scope: str = Field(min_length=1)
    required_inputs: list[str] = Field(default_factory=list)
    evidence_requirements: list[str] = Field(default_factory=list)
    parameters: dict[str, Any] = Field(default_factory=dict)
    tolerance: ToleranceConfig | None = None
    min_input_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    clause: ClauseCitationConfig | None = None
    suggested_action: str = Field(min_length=1)
    approval: ApprovalConfig | None = None

    @field_validator("rule_id")
    @classmethod
    def _validate_rule_id(cls, v: str) -> str:
        if not _RULE_ID_RE.match(v):
            raise ValueError(f"Invalid rule_id '{v}'; expected format like CH001 or IRC001.")
        return v

    @field_validator("version")
    @classmethod
    def _validate_version(cls, v: str) -> str:
        if not _SEMVER_RE.match(v):
            raise ValueError(f"Invalid version '{v}'; expected semantic version X.Y.Z.")
        return v


def load_rule_config_file(path: Path) -> RuleConfig:
    """Load and strictly validate a single YAML rule configuration file."""
    if not path.exists() or not path.is_file():
        raise RuleConfigError(f"Rule config file not found: {path}")

    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise RuleConfigError(f"Malformed YAML in {path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise RuleConfigError(f"Rule config {path} must be a YAML mapping, got {type(raw).__name__}.")

    rule_id_hint = raw.get("rule_id", path.stem)
    try:
        return RuleConfig.model_validate(raw)
    except ValidationError as exc:
        raise RuleConfigError(f"Invalid rule config for '{rule_id_hint}' ({path}): {exc}") from exc


def load_all_rule_configs(configs_dir: Path = DEFAULT_RULE_CONFIGS_DIR) -> dict[str, RuleConfig]:
    """Load all *.yaml rule configurations from configs_dir, rejecting duplicate rule IDs."""
    if not configs_dir.exists() or not configs_dir.is_dir():
        raise RuleConfigError(f"Rule configs directory not found: {configs_dir}")

    configs: dict[str, RuleConfig] = {}
    for yaml_path in sorted(configs_dir.glob("*.yaml")):
        cfg = load_rule_config_file(yaml_path)
        if cfg.rule_id in configs:
            raise RuleConfigError(f"Duplicate rule_id '{cfg.rule_id}' found in {yaml_path}.")
        configs[cfg.rule_id] = cfg
    return configs


def load_rule_config(rule_id: str, configs_dir: Path = DEFAULT_RULE_CONFIGS_DIR) -> RuleConfig:
    """Load a single rule configuration by rule_id, failing loudly if missing."""
    target = configs_dir / f"{rule_id}.yaml"
    if not target.exists():
        raise RuleConfigError(f"Required rule config '{rule_id}' not found at {target}")
    cfg = load_rule_config_file(target)
    if cfg.rule_id != rule_id:
        raise RuleConfigError(f"Rule config {target} declares rule_id '{cfg.rule_id}', expected '{rule_id}'.")
    return cfg


def compute_config_sha256(cfg: RuleConfig) -> str:
    """Compute a deterministic SHA-256 hex digest over the canonical JSON of a RuleConfig."""
    canonical = json.dumps(cfg.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
