"""Shared FastAPI dependencies: database + authenticated user."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.database import get_db
from app.core.security import JWTError, decode_token
from app.schemas.auth import UserPublic
from app.services import user_service

bearer_scheme = HTTPBearer(auto_error=False)


def _credentials_error(detail: str = "Not authenticated") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Any = Depends(get_db),
) -> UserPublic:
    if credentials is None or not credentials.credentials:
        raise _credentials_error()

    token = credentials.credentials
    try:
        payload = decode_token(token)
    except JWTError:
        raise _credentials_error("Invalid or expired token")

    if payload.get("type") != "access":
        raise _credentials_error("Invalid token type")

    # Reject tokens that have been revoked via logout.
    record = db.token_blocklist.find_one({"token": token})
    if record is not None:
        raise _credentials_error("Token has been revoked")

    user_id = payload.get("sub")
    if not user_id:
        raise _credentials_error()
    user = user_service.get_user_by_id(db, user_id)
    if user is None:
        raise _credentials_error("User no longer exists")
    return user_service.serialize_user(user)


def blocklist_token(db: Any, token: str, expires_at: datetime) -> None:
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    db.token_blocklist.update_one(
        {"token": token},
        {"$set": {"token": token, "expires_at": expires_at}},
        upsert=True,
    )
