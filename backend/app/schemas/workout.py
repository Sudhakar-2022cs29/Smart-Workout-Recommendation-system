"""Workout history / session schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class WorkoutSessionCreate(BaseModel):
    recommendation_id: str | None = None
    category: str = Field(min_length=1, max_length=60)
    title: str = Field(default="Workout session", max_length=120)
    duration_min: int = Field(ge=1, le=600)
    performed_at: datetime | None = None
    intensity: Literal["low", "moderate", "high"] = "moderate"
    calories_burned: float | None = Field(
        default=None,
        ge=0,
        le=5000,
        description="Optional. Only provide measured or clearly estimated values.",
    )
    calories_estimated: bool = False
    notes: str | None = Field(default=None, max_length=500)
    completed: bool = True

    @field_validator("performed_at")
    @classmethod
    def _strip_tz(cls, value: datetime | None) -> datetime | None:
        return value


class WorkoutSessionPublic(BaseModel):
    id: str
    user_id: str
    recommendation_id: str | None
    category: str
    title: str
    duration_min: int
    intensity: str
    calories_burned: float | None
    calories_estimated: bool
    notes: str | None
    completed: bool
    performed_at: datetime
    created_at: datetime


class PaginatedSessions(BaseModel):
    items: list[WorkoutSessionPublic]
    total: int
    page: int
    page_size: int
    pages: int
