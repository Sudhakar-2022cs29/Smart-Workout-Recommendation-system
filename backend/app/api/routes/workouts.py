"""Workout session history endpoints (authenticated, user-isolated)."""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_current_user
from app.core.database import get_db
from app.schemas.auth import UserPublic
from app.schemas.workout import (
    PaginatedSessions,
    WorkoutSessionCreate,
    WorkoutSessionPublic,
)
from app.services import workout_service

router = APIRouter(prefix="/workouts", tags=["workouts"])


@router.post("/history", response_model=WorkoutSessionPublic, status_code=status.HTTP_201_CREATED)
def log_session(
    payload: WorkoutSessionCreate,
    current: UserPublic = Depends(get_current_user),
    db: Any = Depends(get_db),
) -> WorkoutSessionPublic:
    # If a recommendation id is supplied it must belong to the same user.
    if payload.recommendation_id and not workout_service.recommendation_exists(
        db, current.id, payload.recommendation_id
    ):
        from fastapi import HTTPException

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found")
    return workout_service.create_session(db, current.id, payload)


@router.get("/history", response_model=PaginatedSessions)
def get_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    category: str | None = None,
    sort: Literal["performed_at", "duration_min", "created_at"] = "performed_at",
    order: Literal["asc", "desc"] = "desc",
    current: UserPublic = Depends(get_current_user),
    db: Any = Depends(get_db),
) -> PaginatedSessions:
    return workout_service.list_sessions(
        db,
        current.id,
        page=page,
        page_size=page_size,
        category=category,
        sort=sort,
        order=order,
    )
