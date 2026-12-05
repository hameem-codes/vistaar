"""Tests for Task 13: YAML rule configs and YAML-driven min_input_confidence gating."""

from pathlib import Path

from backend.validation.config_loader import load_all_rule_configs
from backend.validation.models import Severity


def test_all_ten_yaml_configs_have_080_min_confidence_and_corrected_severities() -> None:
    configs = load_all_rule_configs()
    assert len(configs) >= 10
    for rule_id, cfg in configs.items():
        assert cfg.min_input_confidence == 0.80, f"{rule_id} missing min_input_confidence=0.80"
    assert configs["CP001"].default_severity == Severity.ADVISORY
    assert configs["BQ003"].default_severity == Severity.MAJOR
    assert configs["IRC001"].clause is not None
    assert "provisional" in configs["IRC001"].clause.verification_status.lower()
