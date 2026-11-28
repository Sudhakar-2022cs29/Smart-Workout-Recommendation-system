"""Shared pytest fixtures.

Every test gets a fresh in-memory ``mongomock`` database and a freshly loaded
ML service so tests are fully isolated from one another.
"""
from __future__ import annotations

import os

# Force the in-memory backend before app settings are first read.
os.environ.setdefault("USE_MONGOMOCK", "true")
os.environ.pop("MONGODB_URI", None)

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client():
    from app.core.database import reset_database
    from app.main import app
    from app.services.ml_service import MLService

    reset_database()
    MLService.reset()
    with TestClient(app) as test_client:
        yield test_client
    reset_database()
    MLService.reset()


@pytest.fixture()
def make_user(client):
    """Register a user and return ``(auth_headers, token_response)``."""

    def _make(email: str, password: str = "password123", full_name: str = "Test User"):
        response = client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": password, "full_name": full_name},
        )
        assert response.status_code == 201, response.text
        body = response.json()
        headers = {"Authorization": f"Bearer {body['access_token']}"}
        return headers, body

    return _make


@pytest.fixture()
def auth(make_user):
    headers, body = make_user("user@example.com")
    return {"headers": headers, "user": body["user"]}


@pytest.fixture()
def recommender_payload():
    return {
        "age": 32,
        "fitness_goal": "fat_loss",
        "experience_level": "beginner",
        "injury_constraint": "none",
        "height_cm": 180,
        "weight_kg": 82,
        "workout_duration_min": 45,
        "workout_frequency_per_week": 4,
    }


@pytest.fixture()
def profile_payload():
    return {
        "age": 32,
        "gender": "male",
        "height_cm": 180,
        "weight_kg": 82,
        "fitness_goal": "muscle_gain",
        "experience_level": "intermediate",
        "activity_level": "moderate",
        "injury_constraint": "none",
        "workout_duration_min": 60,
        "workout_frequency_per_week": 5,
    }
