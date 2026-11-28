"""Analytics derived entirely from the user's real stored records."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

from app.schemas.analytics import (
    AnalyticsSummary,
    CategorySlice,
    TrendPoint,
    WeeklyPoint,
)


def _week_start(dt: datetime) -> datetime:
    return (dt - timedelta(days=dt.weekday())).replace(
        hour=0, minute=0, second=0, microsecond=0
    )


def _current_streak(days_with_sessions: set) -> int:
    today = datetime.now(timezone.utc).date()
    streak = 0
    cursor = today
    while cursor in days_with_sessions:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def summarize(db: Any, user_id: str, weeks: int = 8, trend_days: int = 30) -> AnalyticsSummary:
    sessions = list(db.workout_sessions.find({"user_id": user_id}))
    recommendations_count = db.recommendations.count_documents({"user_id": user_id})

    if not sessions:
        return AnalyticsSummary(
            total_sessions=0,
            total_minutes=0,
            average_session_minutes=0.0,
            current_streak_days=0,
            total_calories=0.0,
            calories_records=0,
            recommendations_count=recommendations_count,
            weekly_frequency=[],
            category_breakdown=[],
            duration_trend=[],
            has_data=False,
            note=(
                "No workout sessions recorded yet. Log a completed session to see "
                "real analytics. SmartFit AI does not fabricate analytics data."
            ),
        )

    total_minutes = sum(int(s["duration_min"]) for s in sessions)
    calorie_values = [
        float(s["calories_burned"]) for s in sessions if s.get("calories_burned") is not None
    ]

    category_minutes: dict[str, int] = defaultdict(int)
    category_sessions: dict[str, int] = defaultdict(int)
    for s in sessions:
        category_minutes[s["category"]] += int(s["duration_min"])
        category_sessions[s["category"]] += 1

    # weekly buckets
    now = datetime.now(timezone.utc)
    week_buckets: dict[datetime, dict[str, int]] = defaultdict(lambda: {"sessions": 0, "minutes": 0})
    for s in sessions:
        performed = s["performed_at"]
        if performed.tzinfo is None:
            performed = performed.replace(tzinfo=timezone.utc)
        ws = _week_start(performed)
        week_buckets[ws]["sessions"] += 1
        week_buckets[ws]["minutes"] += int(s["duration_min"])
    current_week = _week_start(now)
    weekly = []
    for i in range(weeks - 1, -1, -1):
        ws = current_week - timedelta(weeks=i)
        bucket = week_buckets.get(ws, {"sessions": 0, "minutes": 0})
        weekly.append(
            WeeklyPoint(week_start=ws.date().isoformat(), **bucket)
        )

    # daily trend
    trend_start = (now - timedelta(days=trend_days - 1)).date()
    daily: dict[str, dict[str, int]] = defaultdict(lambda: {"minutes": 0, "sessions": 0})
    for s in sessions:
        performed = s["performed_at"]
        if performed.tzinfo is None:
            performed = performed.replace(tzinfo=timezone.utc)
        day = performed.date()
        if day >= trend_start:
            key = day.isoformat()
            daily[key]["minutes"] += int(s["duration_min"])
            daily[key]["sessions"] += 1
    trend = []
    for i in range(trend_days - 1, -1, -1):
        day = (now - timedelta(days=i)).date().isoformat()
        bucket = daily.get(day, {"minutes": 0, "sessions": 0})
        trend.append(TrendPoint(date=day, **bucket))

    days_with_sessions = set()
    for s in sessions:
        performed = s["performed_at"]
        if performed.tzinfo is None:
            performed = performed.replace(tzinfo=timezone.utc)
        days_with_sessions.add(performed.date())

    breakdown = sorted(
        (
            CategorySlice(category=c, sessions=category_sessions[c], minutes=category_minutes[c])
            for c in category_sessions
        ),
        key=lambda x: x.minutes,
        reverse=True,
    )

    return AnalyticsSummary(
        total_sessions=len(sessions),
        total_minutes=total_minutes,
        average_session_minutes=round(total_minutes / len(sessions), 1),
        current_streak_days=_current_streak(days_with_sessions),
        total_calories=round(sum(calorie_values), 1),
        calories_records=len(calorie_values),
        recommendations_count=recommendations_count,
        weekly_frequency=weekly,
        category_breakdown=breakdown,
        duration_trend=trend,
        has_data=True,
        note=(
            "Calories are summed only from values you explicitly provided and are "
            "not estimated by SmartFit AI. BMI and ratings are informational."
        ),
    )
