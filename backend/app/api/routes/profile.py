"""Fitness profile endpoints (onboarding + settings)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Depends, status

from app.api.deps import get_current_user
from app.core.database import get_db
from app.schemas.auth import UserPublic
from app.schemas.profile import ProfilePublic
from app.schemas.profile import ProfileUpsert
from app.services import user_service

router = APIRouter(prefix="/profile", tags=["profile"])


@router.put("", response_model=ProfilePublic)
def upsert_profile(
    payload: ProfileUpsert,
    current: UserPublic = Depends(get_current_user),
    db: Any = Depends(get_db),
) -> ProfilePublic:
    doc = user_service.upsert_profile(db, current.id, payload)
    return _serialize(doc)


@router.get("", response_model=ProfilePublic)
def get_profile(
    current: UserPublic = Depends(get_current_user),
    db: Any = Depends(get_db),
) -> ProfilePublic:
    doc = user_service.get_profile(db, current.id)
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No fitness profile yet. Complete onboarding first.",
        )
    return _serialize(doc)


def _serialize(doc: dict[str, Any]) -> ProfilePublic:
    data = {k: v for k, v in doc.items() if k not in {"_id", "user_id", "created_at"}}
    return ProfilePublic(id=str(doc.get("_id", "")) if doc.get("_id") else None, **data)
