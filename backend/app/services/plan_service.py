"""Builds a structured weekly workout plan.

Category selection is model-driven (via ``recommendation_service``). Exercise
selection prefers the model's ranking but falls back to the dataset's
highest-rated real exercises if the model is unavailable. Volume and schedule
come from the transparent ``rules`` layer.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.schemas.common import pretty_category
from app.schemas.recommendation import (
    ExercisePlanItem,
    PlanDay,
    PlanResponse,
    PlanSummary,
    RecommenderInput,
)
from app.services import rules
from app.services.ml_service import MLService
from app.services.recommendation_service import _bmi_info, predict


def _exercises_per_session(duration_min: int) -> int:
    if duration_min <= 25:
        return 3
    if duration_min <= 40:
        return 4
    if duration_min <= 55:
        return 5
    return 6


def _ranked_exercises(payload: RecommenderInput, category: str) -> list[dict]:
    ml = MLService.get()
    blocked_muscles = rules.discouraged_muscles(payload.injury_constraint.value)
    if ml.available:
        ranked = ml.score_exercises(payload.model_dump(), category)
    else:
        ranked = sorted(
            ml.catalog.get(category, []),
            key=lambda e: (e.get("mean_rating", 0), e.get("n_ratings", 0)),
            reverse=True,
        )
    return [e for e in ranked if e.get("target_muscle") not in blocked_muscles]


def _schedule_days(frequency: int) -> list[str]:
    """Spread sessions across the week with at least one rest day when possible."""
    frequency = max(1, min(frequency, 7))
    if frequency >= 7:
        return rules.WEEKDAYS
    picks = {
        1: ["Wednesday"],
        2: ["Monday", "Thursday"],
        3: ["Monday", "Wednesday", "Friday"],
        4: ["Monday", "Tuesday", "Thursday", "Saturday"],
        5: ["Monday", "Tuesday", "Wednesday", "Friday", "Saturday"],
        6: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
    }[frequency]
    return picks


def build_plan(payload: RecommenderInput) -> PlanResponse:
    prediction = predict(payload)
    category = prediction.recommended_category
    ml = MLService.get()

    ranked = _ranked_exercises(payload, category)
    sets, reps, rest = rules.safe_volume(
        payload.experience_level.value, payload.fitness_goal.value
    )
    per_session = _exercises_per_session(payload.workout_duration_min)
    days = _schedule_days(payload.workout_frequency_per_week)

    instruction = rules.CATEGORY_INSTRUCTIONS.get(category, rules.GENERAL_INSTRUCTIONS)

    weekly_plan: list[PlanDay] = []
    if ranked:
        for index, day in enumerate(days):
            offset = (index * per_session) % max(len(ranked), 1)
            selected = [ranked[(offset + i) % len(ranked)] for i in range(min(per_session, len(ranked)))]
            items = [
                ExercisePlanItem(
                    name=e["exercise_name"],
                    equipment=e.get("equipment", "unknown"),
                    target_muscle=e.get("target_muscle", "unknown"),
                    sets=sets,
                    reps=reps,
                    rest_seconds=rest,
                    dataset_mean_rating=round(float(e.get("mean_rating", 0)), 2),
                    instructions=instruction,
                )
                for e in selected
            ]
            weekly_plan.append(
                PlanDay(
                    day=day,
                    focus=pretty_category(category),
                    duration_min=payload.workout_duration_min,
                    exercises=items,
                    notes=(
                        "Warm up for 5-10 minutes and cool down afterwards."
                        if index == 0
                        else None
                    ),
                )
            )
    else:
        weekly_plan.append(
            PlanDay(
                day=days[0],
                focus=pretty_category(category),
                duration_min=payload.workout_duration_min,
                exercises=[],
                notes="No exercises available for this category in the catalog.",
            )
        )

    total_minutes = sum(day.duration_min for day in weekly_plan)
    return PlanResponse(
        generated_at=datetime.now(timezone.utc),
        model_version=prediction.model_version,
        source=prediction.source,
        recommended_category=category,
        recommended_category_label=pretty_category(category),
        confidence=prediction.confidence,
        bmi=_bmi_info(payload),
        weekly_plan=weekly_plan,
        summary=PlanSummary(
            days_per_week=len(days),
            session_duration_min=payload.workout_duration_min,
            estimated_weekly_minutes=total_minutes,
        ),
        explanation=prediction.explanation,
        safety_notice=rules.SAFETY_NOTICE,
        planning_disclaimer=rules.PLANNING_DISCLAIMER,
    )
