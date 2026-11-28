"""Analytics schemas (all values derive from stored records)."""
from __future__ import annotations

from pydantic import BaseModel


class WeeklyPoint(BaseModel):
    week_start: str
    sessions: int
    minutes: int


class CategorySlice(BaseModel):
    category: str
    sessions: int
    minutes: int


class TrendPoint(BaseModel):
    date: str
    minutes: int
    sessions: int


class AnalyticsSummary(BaseModel):
    total_sessions: int
    total_minutes: int
    average_session_minutes: float
    current_streak_days: int
    total_calories: float
    calories_records: int
    recommendations_count: int
    weekly_frequency: list[WeeklyPoint]
    category_breakdown: list[CategorySlice]
    duration_trend: list[TrendPoint]
    has_data: bool
    note: str
