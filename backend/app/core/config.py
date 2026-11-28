"""Application configuration loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MODEL_DIR = REPO_ROOT / "ml" / "models"


class Settings(BaseSettings):
    """Runtime settings. All values can be overridden via environment variables."""

    model_config = SettingsConfigDict(
        env_file=(".env", str(REPO_ROOT / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SmartFit AI API"
    environment: str = Field(default="development")
    api_v1_prefix: str = "/api/v1"

    # Security -----------------------------------------------------------
    secret_key: str = Field(
        default="dev-insecure-secret-change-me",
        description="HS256 signing key. MUST be overridden in production.",
    )
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    # Database -----------------------------------------------------------
    mongodb_uri: str | None = Field(
        default=None,
        description="MongoDB connection string (Atlas or local). Empty -> mongomock.",
    )
    mongodb_db: str = "smartfit"
    use_mongomock: bool = Field(
        default=True,
        description="Use an in-memory MongoDB mock when no URI is configured.",
    )

    # ML -----------------------------------------------------------------
    model_dir: Path = DEFAULT_MODEL_DIR

    # HTTP ---------------------------------------------------------------
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_request_bytes: int = 1024 * 1024  # 1 MiB request body limit

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in {"production", "prod"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
