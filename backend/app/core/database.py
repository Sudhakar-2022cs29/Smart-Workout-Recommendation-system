"""MongoDB connection handling with a safe local fallback.

If ``MONGODB_URI`` is unset (or unreachable) the app uses an in-memory
``mongomock`` database. This keeps local development and the test suite fully
functional without a running MongoDB, while a real URI transparently enables
Atlas or a self-hosted instance.
"""
from __future__ import annotations

import logging
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger("smartfit.database")

_client: Any = None
_db: Any = None
_backend: str = "uninitialised"


def init_database() -> tuple[Any, str]:
    """Create the database handle. Returns ``(db, backend_name)``."""
    global _client, _db, _backend
    if _db is not None:
        return _db, _backend

    settings = get_settings()

    if settings.use_mongomock or not settings.mongodb_uri:
        import mongomock

        _client = mongomock.MongoClient()
        _db = _client[settings.mongodb_db]
        _backend = "mongomock"
        logger.warning(
            "Using in-memory mongomock database. Set MONGODB_URI for persistence."
        )
        _ensure_indexes(_db)
        return _db, _backend

    from pymongo import MongoClient
    from pymongo.errors import PyMongoError

    try:
        client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=4000)
        client.admin.command("ping")
    except PyMongoError as exc:  # pragma: no cover - depends on environment
        logger.error("MongoDB unreachable (%s); falling back to mongomock.", exc)
        import mongomock

        _client = mongomock.MongoClient()
        _db = _client[settings.mongodb_db]
        _backend = "mongomock-fallback"
        _ensure_indexes(_db)
        return _db, _backend

    _client = client
    _db = client[settings.mongodb_db]
    _backend = "mongodb"
    _ensure_indexes(_db)
    logger.info("Connected to MongoDB database '%s'.", settings.mongodb_db)
    return _db, _backend


def _ensure_indexes(db: Any) -> None:
    db.users.create_index("email", unique=True)
    db.profiles.create_index("user_id", unique=True)
    db.recommendations.create_index([("user_id", 1), ("created_at", -1)])
    db.workout_sessions.create_index([("user_id", 1), ("performed_at", -1)])
    db.token_blocklist.create_index("expires_at", expireAfterSeconds=0)


def get_db() -> Any:
    """FastAPI dependency returning the database handle."""
    return init_database()[0]


def get_backend_name() -> str:
    return _backend


def close_database() -> None:
    global _client, _db, _backend
    if _client is not None and _backend == "mongodb":
        try:
            _client.close()
        except Exception:  # pragma: no cover
            pass
    _client = None
    _db = None
    _backend = "uninitialised"


def reset_database() -> None:
    """Drop the cached handle. Used by the test suite."""
    close_database()
