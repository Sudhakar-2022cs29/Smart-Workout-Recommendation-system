"""Shared enums and small value objects."""
from __future__ import annotations

from enum import Enum


class FitnessGoal(str, Enum):
    endurance = "endurance"
    fat_loss = "fat_loss"
    general_fitness = "general_fitness"
    mobility = "mobility"
    muscle_gain = "muscle_gain"


class ExperienceLevel(str, Enum):
    beginner = "beginner"
    intermediate = "intermediate"
    advanced = "advanced"


class InjuryConstraint(str, Enum):
    none = "none"
    knee_pain = "knee_pain"
    back_pain = "back_pain"
    shoulder_injury = "shoulder_injury"


class ActivityLevel(str, Enum):
    sedentary = "sedentary"
    light = "light"
    moderate = "moderate"
    active = "active"
    very_active = "very_active"


class Gender(str, Enum):
    male = "male"
    female = "female"
    other = "other"
    prefer_not_to_say = "prefer_not_to_say"


CATEGORY_LABELS: dict[str, str] = {
    "upper arms": "Upper Arms",
    "upper legs": "Upper Legs",
    "lower arms": "Lower Arms",
    "lower legs": "Lower Legs",
    "back": "Back",
    "chest": "Chest",
    "waist": "Core / Waist",
    "shoulders": "Shoulders",
    "neck": "Neck",
    "cardio": "Cardio",
}


def pretty_category(category: str) -> str:
    return CATEGORY_LABELS.get(category, category.replace("_", " ").title())
