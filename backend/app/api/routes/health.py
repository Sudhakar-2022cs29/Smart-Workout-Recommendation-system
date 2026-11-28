"""Service health endpoint."""
from __future__ import annotations

from fastapi import APIRouter

from app.core.config import get_settings
from app.core.database import get_backend_name
from app.services.ml_service import MLService

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    ml = MLService.get()
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.environment,
        "database_backend": get_backend_name(),
        "model_available": ml.available,
        "model_version": ml.metadata.get("model_version"),
    }
