"""Health-check API routes."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from backend.config import Settings, get_settings

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Health-check payload."""

    status: str
    app_name: str
    version: str
    environment: str
    datasets_dir: str
    datasets_accessible: bool
    timestamp_utc: datetime


@router.get("/health", response_model=HealthResponse, summary="Service health check")
def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Verify the FastAPI service is running and check dataset directory access."""
    datasets_path = settings.resolved_datasets_dir
    accessible = datasets_path.exists() and datasets_path.is_dir()
    return HealthResponse(
        status="healthy" if accessible else "degraded",
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        datasets_dir=str(datasets_path),
        datasets_accessible=accessible,
        timestamp_utc=datetime.now(timezone.utc),
    )
