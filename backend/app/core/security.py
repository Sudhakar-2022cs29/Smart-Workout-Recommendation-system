"""Password hashing, JWT creation/verification and token revocation."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

# pbkdf2_sha256 avoids a hard dependency on the native bcrypt bindings while
# remaining a vetted, salted, iterated password hash.
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except ValueError:
        return False


def create_access_token(subject: str, expires_minutes: int | None = None) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=expires_minutes or settings.access_token_expire_minutes
    )
    payload: dict[str, Any] = {
        "sub": subject,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access",
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])


def token_expiry(token: str) -> datetime:
    """Return the (UTC) expiry of a token, falling back to now on error."""
    try:
        payload = decode_token(token)
        return datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    except (JWTError, KeyError, TypeError):
        return datetime.now(timezone.utc)


__all__ = [
    "hash_password",
    "verify_password",
    "create_access_token",
    "decode_token",
    "token_expiry",
    "JWTError",
]
