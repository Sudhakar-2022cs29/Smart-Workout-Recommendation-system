"""Recommendation request/response schemas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import (
    ExperienceLevel,
    FitnessGoal,
    InjuryConstraint,
)


class RecommenderInput(BaseModel):
    """Inputs collected from the fitness questionnaire.

    Only ``age``, ``fitness_goal``, ``experience_level`` and
    ``injury_constraint`` are sent to the ML model (they are the profile
    features the model was trained on). The remaining fields drive BMI
    reporting and the rules-based planning layer.
    """

    age: int = Field(ge=13, le=100)
    fitness_goal: FitnessGoal
    experience_level: ExperienceLevel
    injury_constraint: InjuryConstraint = InjuryConstraint.none
    height_cm: float | None = Field(default=None, ge=100, le=250)
    weight_kg: float | None = Field(default=None, ge=30, le=300)
    workout_duration_min: int = Field(default=45, ge=10, le=180)
    workout_frequency_per_week: int = Field(default=4, ge=1, le=7)


class BmiInfo(BaseModel):
    value: float | None
    category: str | None


class CategoryScore(BaseModel):
    category: str
    label: str
    score: float


class PredictResponse(BaseModel):
    generated_at: datetime
    model_version: str
    source: str = Field(description="'ml_model' or 'rules_fallback'")
    recommended_category: str
    recommended_category_label: str
    confidence: float | None = Field(
        description="Mean model P(rating>=4) for the selected category's exercises. "
        "Not a clinical measure."
    )
    alternatives: list[CategoryScore]
    bmi: BmiInfo
    explanation: str
    safety_notice: str


class ExercisePlanItem(BaseModel):
    name: str
    equipment: str
    target_muscle: str
    sets: int
    reps: str
    rest_seconds: int
    dataset_mean_rating: float
    instructions: str


class PlanDay(BaseModel):
    day: str
    focus: str
    duration_min: int
    exercises: list[ExercisePlanItem]
    notes: str | None = None


class PlanSummary(BaseModel):
    days_per_week: int
    session_duration_min: int
    estimated_weekly_minutes: int


class RecommendationSave(BaseModel):
    """Persist a generated recommendation to the user's history."""

    category: str = Field(min_length=1, max_length=60)
    source: str = "ml_model"
    confidence: float | None = Field(default=None, ge=0, le=1)
    profile: RecommenderInput


class RecommendationPublic(BaseModel):
    id: str
    user_id: str
    category: str
    category_label: str
    source: str
    confidence: float | None
    profile: RecommenderInput
    created_at: datetime


class PaginatedRecommendations(BaseModel):
    items: list[RecommendationPublic]
    total: int
    page: int
    page_size: int
    pages: int


class PlanResponse(BaseModel):
    generated_at: datetime
    model_version: str
    source: str
    recommended_category: str
    recommended_category_label: str
    confidence: float | None
    bmi: BmiInfo
    weekly_plan: list[PlanDay]
    summary: PlanSummary
    explanation: str
    safety_notice: str
    planning_disclaimer: str
