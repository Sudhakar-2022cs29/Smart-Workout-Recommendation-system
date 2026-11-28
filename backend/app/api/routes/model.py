"""Model information endpoints."""
from __future__ import annotations

from fastapi import APIRouter

from app.services.ml_service import MLService

router = APIRouter(prefix="/model", tags=["model"])


@router.get("/info")
def model_info() -> dict:
    """Feature schema, classes, metrics and category stats for the model."""
    return MLService.get().info()
