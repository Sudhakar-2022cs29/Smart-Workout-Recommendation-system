"""Authentication routes: register, login, current user, logout."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from app.api.deps import bearer_scheme, blocklist_token, get_current_user
from app.core.database import get_db
from app.core.security import (
    JWTError,
    create_access_token,
    decode_token,
    token_expiry,
)
from app.schemas.auth import (
    MessageResponse,
    TokenResponse,
    UserLogin,
    UserPublic,
    UserRegister,
)
from app.services import user_service
from app.services.user_service import UserError

router = APIRouter(prefix="/auth", tags=["auth"])


def _token_response(user: dict) -> TokenResponse:
    token = create_access_token(str(user["_id"]))
    return TokenResponse(access_token=token, user=user_service.serialize_user(user))


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Any = Depends(get_db)) -> TokenResponse:
    try:
        user = user_service.create_user(
            db, payload.email, payload.password, payload.full_name
        )
    except UserError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return _token_response(user)


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Any = Depends(get_db)) -> TokenResponse:
    try:
        user = user_service.authenticate(db, payload.email, payload.password)
    except UserError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    return _token_response(user)


@router.get("/me", response_model=UserPublic)
def me(current: UserPublic = Depends(get_current_user)) -> UserPublic:
    return current


@router.post("/logout", response_model=MessageResponse)
def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    current: UserPublic = Depends(get_current_user),
    db: Any = Depends(get_db),
) -> MessageResponse:
    if credentials is not None:
        try:
            decode_token(credentials.credentials)
            blocklist_token(
                db, credentials.credentials, token_expiry(credentials.credentials)
            )
        except JWTError:
            # Token already invalid; logout is still a success from the client view.
            pass
    return MessageResponse(detail="Logged out")
