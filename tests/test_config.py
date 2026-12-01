"""Tests for Vistaar configuration loading and path resolution."""

from pathlib import Path

from backend.config import PROJECT_ROOT, Settings


def test_default_datasets_dir_points_to_project_datasets(monkeypatch) -> None:
    monkeypatch.delenv("VISTAAR_DATASETS_DIR", raising=False)
    settings = Settings(_env_file=None)
    assert settings.resolved_datasets_dir == (PROJECT_ROOT / "Datasets").resolve()


def test_custom_relative_datasets_dir_from_env(monkeypatch) -> None:
    monkeypatch.setenv("VISTAAR_DATASETS_DIR", "CustomData/NH753B")
    settings = Settings(_env_file=None)
    assert settings.resolved_datasets_dir == (PROJECT_ROOT / "CustomData" / "NH753B").resolve()


def test_custom_absolute_datasets_dir_from_env(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("VISTAAR_DATASETS_DIR", str(tmp_path))
    settings = Settings(_env_file=None)
    assert settings.resolved_datasets_dir == tmp_path.resolve()
