"""FastAPI application entry point for Vistaar."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes.ai import router as ai_router
from backend.api.routes.extraction import router as extraction_router
from backend.api.routes.formula_errors import router as formula_errors_router
from backend.api.routes.health import router as health_router
from backend.api.routes.inventory import router as inventory_router
from backend.api.routes.matching import router as matching_router
from backend.api.routes.normalization import router as normalization_router
from backend.api.routes.projects import router as projects_router
from backend.api.routes.reporting import router as reporting_router
from backend.api.routes.validation import router as validation_router
from backend.api.routes.workbench import router as workbench_router
from backend.config import Settings, get_settings
from backend.workbench import WorkbenchStore


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the Vistaar FastAPI application."""
    cfg = settings or get_settings()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if cfg.demo_mode:
            WorkbenchStore(cfg.resolved_processed_data_dir).ensure_hydrated()
        yield

    app = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        description=(
            "Backend foundation for the Vistaar Infrastructure Intelligence & "
            "Validation Platform."
        ),
        lifespan=lifespan,
    )

    if settings is not None:
        app.dependency_overrides[get_settings] = lambda: settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(inventory_router)
    app.include_router(extraction_router)
    app.include_router(normalization_router)
    app.include_router(matching_router)
    app.include_router(validation_router)
    app.include_router(workbench_router)
    app.include_router(reporting_router)
    app.include_router(formula_errors_router)
    app.include_router(projects_router)
    app.include_router(ai_router)
    return app


app = create_app()
