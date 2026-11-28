"""User analytics endpoints."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.core.database import get_db
from app.schemas.analytics import AnalyticsSummary
from app.schemas.auth import UserPublic
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary", response_model=AnalyticsSummary)
def analytics_summary(
    weeks: int = 8,
    trend_days: int = 30,
    current: UserPublic = Depends(get_current_user),
    db: Any = Depends(get_db),
) -> AnalyticsSummary:
    weeks = max(1, min(weeks, 52))
    trend_days = max(1, min(trend_days, 90))
    return analytics_service.summarize(db, current.id, weeks=weeks, trend_days=trend_days)
