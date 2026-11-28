"""Recommendation endpoints: predict, plan, and saved recommendation history."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_current_user
from app.core.database import get_db
from app.schemas.auth import UserPublic
from app.schemas.recommendation import (
    PaginatedRecommendations,
    PlanResponse,
    PredictResponse,
    RecommendationPublic,
    RecommendationSave,
    RecommenderInput,
)
from app.services import plan_service, recommendation_service, workout_service
from app.services.ml_service import ModelUnavailableError

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.post("/predict", response_model=PredictResponse)
def predict_workout(payload: RecommenderInput) -> PredictResponse:
    """Predict a workout category from a fitness profile (no auth required)."""
    return recommendation_service.predict(payload)


@router.post("/plan", response_model=PlanResponse)
def create_plan(payload: RecommenderInput) -> PlanResponse:
    """Generate a structured weekly plan. 503 if the model and catalog are gone."""
    try:
        return plan_service.build_plan(payload)
    except ModelUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        )


@router.post("/history", response_model=RecommendationPublic, status_code=status.HTTP_201_CREATED)
def save_recommendation(
    payload: RecommendationSave,
    current: UserPublic = Depends(get_current_user),
    db: Any = Depends(get_db),
) -> RecommendationPublic:
    return workout_service.save_recommendation(db, current.id, payload)


@router.get("/history", response_model=PaginatedRecommendations)
def recommendation_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    category: str | None = None,
    current: UserPublic = Depends(get_current_user),
    db: Any = Depends(get_db),
) -> PaginatedRecommendations:
    return workout_service.list_recommendations(
        db, current.id, page=page, page_size=page_size, category=category
    )
