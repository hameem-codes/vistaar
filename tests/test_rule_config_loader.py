"""Tests for Rules-as-Data YAML config loader and CH001 migration (P2.1)."""

from pathlib import Path
import pytest

from backend.normalization.models import ChainageSystem, RoadContext, TcsSegment
from backend.validation.base import ValidationContext
from backend.validation.config_loader import (
    RuleConfig,
    RuleConfigError,
    compute_config_sha256,
    load_all_rule_configs,
    load_rule_config,
    load_rule_config_file,
)
from backend.validation.engine import run_validation_engine
from backend.validation.rules.chainage_rules import Ch001ChainageGapsRule


def _tcs(seg_id: str, start_m: int, end_m: int) -> TcsSegment:
    return TcsSegment(
        segment_id=seg_id,
        canonical_key=seg_id,
        start_chainage={"raw_value": f"{start_m}", "normalized_metres": start_m, "chainage_system": ChainageSystem.DESIGN, "chainage_format": "metres", "source_ref": {"document_id": "d1", "file_name": "tcs.pdf", "relative_path": "tcs.pdf", "file_format": "pdf", "reference": "p1"}},
        end_chainage={"raw_value": f"{end_m}", "normalized_metres": end_m, "chainage_system": ChainageSystem.DESIGN, "chainage_format": "metres", "source_ref": {"document_id": "d1", "file_name": "tcs.pdf", "relative_path": "tcs.pdf", "file_format": "pdf", "reference": "p1"}},
        length_m=end_m - start_m,
        tcs_reference="TCS-1",
        road_context=RoadContext.MAIN_CARRIAGEWAY,
        source_refs=[],
    )


def test_default_ch001_config_loads() -> None:
    cfg = load_rule_config("CH001")
    assert cfg.rule_id == "CH001"
    assert cfg.version == "1.0.0"
    assert cfg.enabled is True
    assert cfg.tolerance is not None
    assert cfg.tolerance.value == 1.0
    assert cfg.tolerance.unit == "m"


def test_load_rule_config_missing_file_fails_loudly(tmp_path: Path) -> None:
    with pytest.raises(RuleConfigError, match="not found"):
        load_rule_config("CH999", configs_dir=tmp_path)


def test_load_rule_config_malformed_yaml_fails(tmp_path: Path) -> None:
    bad = tmp_path / "CH001.yaml"
    bad.write_text("rule_id: [unclosed", encoding="utf-8")
    with pytest.raises(RuleConfigError, match="Malformed YAML"):
        load_rule_config_file(bad)


def test_load_rule_config_unknown_field_rejected(tmp_path: Path) -> None:
    f = tmp_path / "CH001.yaml"
    f.write_text(
        "rule_id: CH001\nversion: 1.0.0\nrule_name: X\ndescription: D\n"
        "default_severity: high\napplicable_scope: s\nsuggested_action: a\nunknown_key: 1\n",
        encoding="utf-8",
    )
    with pytest.raises(RuleConfigError, match="Invalid rule config"):
        load_rule_config_file(f)


def test_load_rule_config_invalid_severity_and_confidence_rejected(tmp_path: Path) -> None:
    f = tmp_path / "CH001.yaml"
    f.write_text(
        "rule_id: CH001\nversion: 1.0.0\nrule_name: X\ndescription: D\n"
        "default_severity: bogus\napplicable_scope: s\nsuggested_action: a\n",
        encoding="utf-8",
    )
    with pytest.raises(RuleConfigError):
        load_rule_config_file(f)

    f.write_text(
        "rule_id: CH001\nversion: 1.0.0\nrule_name: X\ndescription: D\n"
        "default_severity: high\napplicable_scope: s\nsuggested_action: a\nmin_input_confidence: 1.5\n",
        encoding="utf-8",
    )
    with pytest.raises(RuleConfigError):
        load_rule_config_file(f)


def test_load_all_rejects_duplicate_rule_ids(tmp_path: Path) -> None:
    content = (
        "rule_id: CH001\nversion: 1.0.0\nrule_name: X\ndescription: D\n"
        "default_severity: high\napplicable_scope: s\nsuggested_action: a\n"
    )
    (tmp_path / "a.yaml").write_text(content, encoding="utf-8")
    (tmp_path / "b.yaml").write_text(content, encoding="utf-8")
    with pytest.raises(RuleConfigError, match="Duplicate rule_id"):
        load_all_rule_configs(tmp_path)


def test_ch001_reads_tolerance_from_config() -> None:
    ctx = ValidationContext(tcs_segments=[_tcs("s1", 0, 100), _tcs("s2", 103, 200)])
    # Default 1.0 m -> 3 m gap is flagged
    res_default = Ch001ChainageGapsRule().evaluate(ctx)
    assert len(res_default.findings) == 1

    # Custom 5.0 m -> 3 m gap is NOT flagged
    cfg_5m = RuleConfig.model_validate({
        "rule_id": "CH001",
        "version": "1.0.1",
        "enabled": True,
        "rule_name": "Chainage Gaps",
        "description": "Test",
        "default_severity": "high",
        "applicable_scope": "design",
        "tolerance": {"value": 5.0, "unit": "m", "mode": "absolute"},
        "suggested_action": "Check",
    })
    res_5m = Ch001ChainageGapsRule(config=cfg_5m).evaluate(ctx)
    assert len(res_5m.findings) == 0


def test_all_ten_yaml_configs_load() -> None:
    configs = load_all_rule_configs()
    expected = {"CH001", "CH002", "CH003", "XD001", "XD002", "BQ001", "BQ002", "BQ003", "CP001", "IRC001", "FE001"}
    assert set(configs.keys()) == expected
    for cfg in configs.values():
        assert cfg.version == "1.0.0"
        assert cfg.enabled is True


def test_validation_report_records_all_yaml_config_sources(tmp_path: Path) -> None:
    report = run_validation_engine(processed_data_dir=tmp_path)
    assert len(report.rule_summaries) == 11
    for s in report.rule_summaries:
        assert s.config_source == "yaml:1.0.0"
        assert s.config_sha256 is not None
        assert len(s.config_sha256) == 64
    assert report.skipped_ambiguous_links == 0
    assert report.skipped_low_confidence_findings == 0


def test_ch001_disabled_in_config_skips_cleanly() -> None:
    ctx = ValidationContext(tcs_segments=[_tcs("s1", 0, 100), _tcs("s2", 105, 200)])
    cfg_disabled = load_rule_config("CH001").model_copy(update={"enabled": False})
    res = Ch001ChainageGapsRule(config=cfg_disabled).evaluate(ctx)
    assert res.status == "skipped"
    assert res.skip_reason == "Rule disabled in configuration."
    assert res.findings == []


def test_compute_config_sha256_deterministic_and_sensitive() -> None:
    cfg1 = load_rule_config("CH001")
    cfg2 = RuleConfig.model_validate(cfg1.model_dump())
    assert compute_config_sha256(cfg1) == compute_config_sha256(cfg2)
    cfg_changed = cfg1.model_copy(update={"version": "1.0.1"})
    assert compute_config_sha256(cfg1) != compute_config_sha256(cfg_changed)


def test_prd_severity_canonical_and_legacy_aliases() -> None:
    from backend.validation.models import Severity

    assert Severity("Critical") == Severity.CRITICAL
    assert Severity("Major") == Severity.MAJOR
    assert Severity("Minor") == Severity.MINOR
    assert Severity("Advisory") == Severity.ADVISORY

    assert Severity("critical") == Severity.CRITICAL
    assert Severity("high") == Severity.MAJOR
    assert Severity("medium") == Severity.MINOR
    assert Severity("low") == Severity.ADVISORY
    assert Severity("info") == Severity.ADVISORY


def test_hardened_rules_reject_missing_required_params() -> None:
    from backend.validation.rules.boq_rules import Bq002DuplicateBoqItemsRule
    from backend.validation.rules.chainage_rules import Ch003StructuresOutsideLimitsRule
    from backend.validation.rules.completeness_rules import Cp001MissingScheduleDrawingRefsRule
    from backend.validation.rules.irc_rules import Irc001UnderpassHorizontalClearanceRule

    with pytest.raises(ValueError, match="tolerance"):
        Ch003StructuresOutsideLimitsRule(config=load_rule_config("CH003").model_copy(update={"tolerance": None}))
    with pytest.raises(ValueError, match="min_description_length"):
        Bq002DuplicateBoqItemsRule(config=load_rule_config("BQ002").model_copy(update={"parameters": {}}))
    with pytest.raises(ValueError, match="expected_dpr_categories"):
        Cp001MissingScheduleDrawingRefsRule(config=load_rule_config("CP001").model_copy(update={"parameters": {}}))
    with pytest.raises(ValueError, match="min_horizontal_clearance_m"):
        Irc001UnderpassHorizontalClearanceRule(config=load_rule_config("IRC001").model_copy(update={"parameters": {}}))
