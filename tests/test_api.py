"""API tests for Vistaar health and inventory endpoints."""

from pathlib import Path
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app


def test_health_endpoint_with_real_datasets() -> None:
    app = create_app(Settings(_env_file=None))
    client = TestClient(app)

    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "healthy"
    assert payload["datasets_accessible"] is True


def test_health_endpoint_degraded_when_datasets_missing(tmp_path: Path) -> None:
    missing = tmp_path / "missing_datasets"
    app = create_app(Settings(_env_file=None, datasets_dir=missing))
    client = TestClient(app)

    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["datasets_accessible"] is False


def test_inventory_endpoint_returns_15_files_and_supports_format_filter() -> None:
    app = create_app(Settings(_env_file=None))
    client = TestClient(app)

    response = client.get("/api/v1/inventory")
    assert response.status_code == 200
    payload = response.json()
    assert payload["exists"] is True
    assert payload["total_files"] == 15
    assert len(payload["files"]) == 15

    xlsx_response = client.get("/api/v1/inventory", params={"doc_format": "xlsx"})
    assert xlsx_response.status_code == 200
    xlsx_payload = xlsx_response.json()
    assert xlsx_payload["total_files"] == 2
    assert all(f["format"] == "xlsx" for f in xlsx_payload["files"])


def test_inventory_endpoint_returns_404_when_datasets_missing(tmp_path: Path) -> None:
    missing = tmp_path / "missing_datasets"
    app = create_app(Settings(_env_file=None, datasets_dir=missing))
    client = TestClient(app)

    response = client.get("/api/v1/inventory")
    assert response.status_code == 404
