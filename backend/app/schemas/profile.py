"""Fitness profile schemas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import (
    ActivityLevel,
    ExperienceLevel,
    FitnessGoal,
    Gender,
    InjuryConstraint,
)


class ProfileBase(BaseModel):
    age: int = Field(ge=13, le=100, description="Age in years")
    gender: Gender | None = None
    height_cm: float = Field(ge=100, le=250)
    weight_kg: float = Field(ge=30, le=300)
    fitness_goal: FitnessGoal
    experience_level: ExperienceLevel
    activity_level: ActivityLevel = ActivityLevel.moderate
    injury_constraint: InjuryConstraint = InjuryConstraint.none
    workout_duration_min: int = Field(default=45, ge=10, le=180)
    workout_frequency_per_week: int = Field(default=4, ge=1, le=7)
    medical_condition: str | None = Field(default=None, max_length=300)


class ProfileUpsert(ProfileBase):
    csv_features_only: bool = True


class ProfilePublic(ProfileBase):
    id: str | None = None
    bmi: float
    bmi_category: str
    updated_at: datetime | None = None

    @model_validator(mode="before")
    @classmethod
    def _inject_bmi(cls, data):  # pragma: no cover - defensive
        return data


def compute_bmi(height_cm: float, weight_kg: float) -> float:
    height_m = height_cm / 100.0
    return round(weight_kg / (height_m * height_m), 1)


def bmi_category(bmi: float) -> str:
    """WHO-style descriptive band. Not a health diagnosis."""
    if bmi < 18.5:
        return "underweight"
    if bmi < 25:
        return "healthy range"
    if bmi < 30:
        return "above healthy range"
    return "well above healthy range"
