"""SmartFit AI FastAPI application entrypoint."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    analytics,
    auth,
    health,
    model,
    profile,
    recommendations,
    workouts,
)
from app.core.config import get_settings
from app.core.database import close_database, init_database
from app.services.ml_service import MLService

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("smartfit")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    _, backend = init_database()
    logger.info("Database backend: %s", backend)
    ml = MLService.get(settings.model_dir)
    if ml.available:
        logger.info("ML model ready (version %s)", ml.metadata.get("model_version"))
    else:
        logger.warning("ML model unavailable: %s", ml.load_error)
    yield
    close_database()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description=(
            "AI-powered smart workout recommender. General fitness information "
            "only - not medical advice."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def enforce_request_size(request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > settings.max_request_bytes:
            return JSONResponse(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                content={"detail": "Request body too large"},
            )
        return await call_next(request)

    prefix = settings.api_v1_prefix
    app.include_router(health.router)  # /health (unversioned for probes)
    app.include_router(health.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix)
    app.include_router(profile.router, prefix=prefix)
    app.include_router(model.router, prefix=prefix)
    app.include_router(recommendations.router, prefix=prefix)
    app.include_router(workouts.router, prefix=prefix)
    app.include_router(analytics.router, prefix=prefix)

    @app.get("/", include_in_schema=False)
    def root() -> dict:
        return {"app": settings.app_name, "docs": "/docs", "health": "/health"}

    return app


app = create_app()
