"""FastAPI application entry point for Vistaar."""

from fastapi import FastAPI

from backend.api.routes.extraction import router as extraction_router
from backend.api.routes.health import router as health_router
from backend.api.routes.inventory import router as inventory_router
from backend.api.routes.normalization import router as normalization_router
from backend.api.routes.validation import router as validation_router
from backend.api.routes.workbench import router as workbench_router
from backend.config import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the Vistaar FastAPI application."""
    cfg = settings or get_settings()
    app = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        description=(
            "Backend foundation for the Vistaar Infrastructure Intelligence & "
            "Validation Platform."
        ),
    )

    if settings is not None:
        app.dependency_overrides[get_settings] = lambda: settings

    app.include_router(health_router)
    app.include_router(inventory_router)
    app.include_router(extraction_router)
    app.include_router(normalization_router)
    app.include_router(validation_router)
    app.include_router(workbench_router)
    return app


app = create_app()
