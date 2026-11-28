"""Recommendation orchestration: model-driven category + safety rules."""
from __future__ import annotations

from datetime import datetime, timezone

from app.schemas.common import ExperienceLevel, FitnessGoal, InjuryConstraint, pretty_category
from app.schemas.profile import bmi_category, compute_bmi
from app.schemas.recommendation import (
    BmiInfo,
    CategoryScore,
    PredictResponse,
    RecommenderInput,
)
from app.services import rules
from app.services.ml_service import MLService, ModelUnavailableError

MIN_CONFIDENCE_NOTE = (
    "Confidence is the model's average predicted probability that the selected "
    "exercise category will be rated highly; it is not a clinical measure."
)


def _bmi_info(payload: RecommenderInput) -> BmiInfo:
    if payload.height_cm and payload.weight_kg:
        value = compute_bmi(payload.height_cm, payload.weight_kg)
        return BmiInfo(value=value, category=bmi_category(value))
    return BmiInfo(value=None, category=None)


def _explanation(
    payload: RecommenderInput, category: str, source: str, blocked: set[str]
) -> str:
    label = pretty_category(category)
    if source == "ml_model":
        base = (
            f"The model scored real exercises for your profile "
            f"(age {payload.age}, goal {payload.fitness_goal.value}, "
            f"experience {payload.experience_level.value}) and selected "
            f"{label}, the category whose exercises it predicts you are most "
            f"likely to rate highly."
        )
    else:
        base = (
            f"The trained model is currently unavailable, so {label} was chosen "
            f"by a transparent rules fallback based on your goal "
            f"({payload.fitness_goal.value}). No model prediction is being shown."
        )
    if blocked:
        base += (
            " Categories conflicting with your stated limitation "
            f"({payload.injury_constraint.value}) were excluded for safety."
        )
    return base


def predict(payload: RecommenderInput) -> PredictResponse:
    ml = MLService.get()
    bmi = _bmi_info(payload)
    blocked = rules.discouraged_categories(payload.injury_constraint.value)

    if ml.available:
        scores = ml.category_scores(payload.model_dump(), top_k=12)
        safe = {c: s for c, s in scores.items() if c not in blocked}
        if not safe:
            safe = scores
        best = max(safe, key=safe.get) if safe else None
        if best is not None:
            ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
            alternatives = [
                CategoryScore(category=c, label=pretty_category(c), score=round(s, 4))
                for c, s in ranked
            ]
            return PredictResponse(
                generated_at=datetime.now(timezone.utc),
                model_version=ml.metadata.get("model_version", "unknown"),
                source="ml_model",
                recommended_category=best,
                recommended_category_label=pretty_category(best),
                confidence=round(float(safe[best]), 4),
                alternatives=alternatives,
                bmi=bmi,
                explanation=_explanation(payload, best, "ml_model", blocked)
                + " " + MIN_CONFIDENCE_NOTE,
                safety_notice=rules.SAFETY_NOTICE,
            )

    # Model unavailable -> clearly labelled rules fallback.
    available = set(ml.catalog.keys()) or {
        "cardio",
        "waist",
        "upper legs",
        "back",
        "chest",
        "upper arms",
    }
    fallback = rules.fallback_category(
        payload.injury_constraint.value, payload.fitness_goal.value, available
    )
    return PredictResponse(
        generated_at=datetime.now(timezone.utc),
        model_version="unavailable",
        source="rules_fallback",
        recommended_category=fallback,
        recommended_category_label=pretty_category(fallback),
        confidence=None,
        alternatives=[],
        bmi=bmi,
        explanation=_explanation(payload, fallback, "rules_fallback", blocked),
        safety_notice=rules.SAFETY_NOTICE,
    )


def score_category(payload: RecommenderInput, category: str) -> list[dict]:
    """Rank a specific category's exercises for the given profile."""
    ml = MLService.get()
    if not ml.available:
        raise ModelUnavailableError(ml.load_error or "Model unavailable")
    return ml.score_exercises(payload.model_dump(), category)
