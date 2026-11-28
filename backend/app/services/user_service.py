"""User account and fitness-profile persistence."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId

from app.core.security import hash_password, verify_password
from app.schemas.auth import UserPublic
from app.schemas.profile import ProfileUpsert, bmi_category, compute_bmi


class UserError(Exception):
    """Business error for user operations."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def serialize_user(doc: dict[str, Any]) -> UserPublic:
    return UserPublic(
        id=str(doc["_id"]),
        email=doc["email"],
        full_name=doc.get("full_name", ""),
        created_at=doc.get("created_at"),
    )


def to_object_id(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError) as exc:
        raise UserError("Invalid identifier") from exc


def get_user_by_id(db: Any, user_id: str) -> dict[str, Any] | None:
    try:
        oid = to_object_id(user_id)
    except UserError:
        return None
    return db.users.find_one({"_id": oid})


def get_user_by_email(db: Any, email: str) -> dict[str, Any] | None:
    return db.users.find_one({"email": email.lower()})


def create_user(db: Any, email: str, password: str, full_name: str) -> dict[str, Any]:
    email = email.lower()
    if get_user_by_email(db, email):
        raise UserError("An account with this email already exists")
    doc = {
        "email": email,
        "full_name": full_name.strip(),
        "hashed_password": hash_password(password),
        "created_at": _now(),
    }
    result = db.users.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


def authenticate(db: Any, email: str, password: str) -> dict[str, Any]:
    user = get_user_by_email(db, email)
    if not user or not verify_password(password, user["hashed_password"]):
        raise UserError("Invalid email or password")
    return user


def upsert_profile(db: Any, user_id: str, payload: ProfileUpsert) -> dict[str, Any]:
    data = payload.model_dump()
    data.pop("csv_features_only", None)
    data = {k: (v.value if hasattr(v, "value") else v) for k, v in data.items()}
    bmi = compute_bmi(payload.height_cm, payload.weight_kg)
    doc = {
        "user_id": user_id,
        **data,
        "bmi": bmi,
        "bmi_category": bmi_category(bmi),
        "updated_at": _now(),
    }
    db.profiles.update_one(
        {"user_id": user_id}, {"$set": doc, "$setOnInsert": {"created_at": _now()}}, upsert=True
    )
    return db.profiles.find_one({"user_id": user_id})


def get_profile(db: Any, user_id: str) -> dict[str, Any] | None:
    return db.profiles.find_one({"user_id": user_id})
