"""Workout recommendations and session history persistence."""
from __future__ import annotations

from datetime import datetime, timezone
from math import ceil
from typing import Any

from bson import ObjectId

from app.schemas.common import pretty_category
from app.schemas.recommendation import (
    PaginatedRecommendations,
    RecommendationPublic,
    RecommendationSave,
)
from app.schemas.workout import (
    PaginatedSessions,
    WorkoutSessionCreate,
    WorkoutSessionPublic,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _serialize_recommendation(doc: dict[str, Any]) -> RecommendationPublic:
    return RecommendationPublic(
        id=str(doc["_id"]),
        user_id=doc["user_id"],
        category=doc["category"],
        category_label=doc.get("category_label") or pretty_category(doc["category"]),
        source=doc.get("source", "ml_model"),
        confidence=doc.get("confidence"),
        profile=doc["profile"],
        created_at=doc["created_at"],
    )


def _serialize_session(doc: dict[str, Any]) -> WorkoutSessionPublic:
    return WorkoutSessionPublic(
        id=str(doc["_id"]),
        user_id=doc["user_id"],
        recommendation_id=doc.get("recommendation_id"),
        category=doc["category"],
        title=doc.get("title", "Workout session"),
        duration_min=doc["duration_min"],
        intensity=doc.get("intensity", "moderate"),
        calories_burned=doc.get("calories_burned"),
        calories_estimated=doc.get("calories_estimated", False),
        notes=doc.get("notes"),
        completed=doc.get("completed", True),
        performed_at=doc["performed_at"],
        created_at=doc["created_at"],
    )


# -- recommendations ---------------------------------------------------------
def save_recommendation(
    db: Any, user_id: str, payload: RecommendationSave
) -> RecommendationPublic:
    doc = {
        "user_id": user_id,
        "category": payload.category,
        "category_label": pretty_category(payload.category),
        "source": payload.source,
        "confidence": payload.confidence,
        "profile": payload.profile.model_dump(mode="json"),
        "created_at": _now(),
    }
    result = db.recommendations.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialize_recommendation(doc)


def list_recommendations(
    db: Any,
    user_id: str,
    page: int = 1,
    page_size: int = 10,
    category: str | None = None,
) -> PaginatedRecommendations:
    query: dict[str, Any] = {"user_id": user_id}
    if category:
        query["category"] = category
    total = db.recommendations.count_documents(query)
    cursor = (
        db.recommendations.find(query)
        .sort("created_at", -1)
        .skip((page - 1) * page_size)
        .limit(page_size)
    )
    items = [_serialize_recommendation(d) for d in cursor]
    return PaginatedRecommendations(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=ceil(total / page_size) if total else 0,
    )


def get_recommendation(db: Any, user_id: str, recommendation_id: str) -> dict | None:
    try:
        oid = ObjectId(recommendation_id)
    except Exception:  # noqa: BLE001
        return None
    return db.recommendations.find_one({"_id": oid, "user_id": user_id})


def recommendation_exists(db: Any, user_id: str, recommendation_id: str) -> bool:
    return get_recommendation(db, user_id, recommendation_id) is not None


# -- sessions ----------------------------------------------------------------
def create_session(
    db: Any, user_id: str, payload: WorkoutSessionCreate
) -> WorkoutSessionPublic:
    performed_at = payload.performed_at or _now()
    if performed_at.tzinfo is None:
        performed_at = performed_at.replace(tzinfo=timezone.utc)
    doc = {
        "user_id": user_id,
        "recommendation_id": payload.recommendation_id,
        "category": payload.category,
        "title": payload.title,
        "duration_min": payload.duration_min,
        "intensity": payload.intensity,
        "calories_burned": payload.calories_burned,
        "calories_estimated": payload.calories_estimated,
        "notes": payload.notes,
        "completed": payload.completed,
        "performed_at": performed_at,
        "created_at": _now(),
    }
    result = db.workout_sessions.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialize_session(doc)


def list_sessions(
    db: Any,
    user_id: str,
    page: int = 1,
    page_size: int = 10,
    category: str | None = None,
    sort: str = "performed_at",
    order: str = "desc",
) -> PaginatedSessions:
    query: dict[str, Any] = {"user_id": user_id}
    if category:
        query["category"] = category
    allowed_sort = {"performed_at", "duration_min", "created_at"}
    sort_field = sort if sort in allowed_sort else "performed_at"
    direction = -1 if order == "desc" else 1
    total = db.workout_sessions.count_documents(query)
    cursor = (
        db.workout_sessions.find(query)
        .sort(sort_field, direction)
        .skip((page - 1) * page_size)
        .limit(page_size)
    )
    items = [_serialize_session(d) for d in cursor]
    return PaginatedSessions(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=ceil(total / page_size) if total else 0,
    )
