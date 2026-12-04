"""Application configuration for Vistaar.

Uses pydantic-settings to load configuration from environment variables and
an optional `.env` file, pointing to the read-only `Datasets` source-of-truth
directory without modifying or duplicating its contents.
"""

from functools import lru_cache
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Runtime settings for the Vistaar backend."""

    model_config = SettingsConfigDict(
        env_prefix="VISTAAR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Vistaar – Infrastructure Intelligence & Validation Platform"
    app_version: str = "0.1.0"
    environment: str = "development"
    host: str = "127.0.0.1"
    port: int = 8000

    datasets_dir: Path = Field(
        default=PROJECT_ROOT / "Datasets",
        description="Path to the read-only source-of-truth DPR dataset directory.",
    )
    processed_data_dir: Path = Field(
        default=PROJECT_ROOT / "processed_data",
        description="Path where structured extraction outputs and manifests are stored.",
    )
    demo_mode: bool = Field(
        default=False,
        description="If True, hydrate workbench from cached outputs on startup without reprocessing Datasets.",
    )
    verification_confidence_threshold: float = Field(
        default=0.80,
        ge=0.0,
        le=1.0,
        description="Minimum confidence required for automatic verification.",
    )

    @property
    def resolved_datasets_dir(self) -> Path:
        """Return an absolute Path to the configured datasets directory."""
        if self.datasets_dir.is_absolute():
            return self.datasets_dir.resolve()
        return (PROJECT_ROOT / self.datasets_dir).resolve()

    @property
    def resolved_processed_data_dir(self) -> Path:
        """Return an absolute Path to the configured processed_data directory."""
        if self.processed_data_dir.is_absolute():
            return self.processed_data_dir.resolve()
        return (PROJECT_ROOT / self.processed_data_dir).resolve()


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
