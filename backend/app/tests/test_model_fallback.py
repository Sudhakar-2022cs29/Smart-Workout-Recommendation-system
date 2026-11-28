"""When model artifacts are missing the API degrades honestly to a rules fallback."""
from __future__ import annotations

import shutil

import pytest


@pytest.fixture()
def no_model(monkeypatch, tmp_path):
    from app.core.config import get_settings
    from app.services.ml_service import MLService

    # Realistic degraded mode: the dataset catalog is still present, only the
    # trained pipeline is gone.
    source = get_settings().model_dir / "exercise_catalog.json"
    shutil.copy(source, tmp_path / "exercise_catalog.json")

    service = MLService(tmp_path)
    assert service.available is False
    assert service.load_error
    assert service.catalog

    monkeypatch.setattr(MLService, "get", classmethod(lambda cls, model_dir=None: service))
    return service


def test_predict_falls_back_to_rules(client, no_model, recommender_payload):
    body = client.post("/api/v1/recommendations/predict", json=recommender_payload).json()
    assert body["source"] == "rules_fallback"
    assert body["model_version"] == "unavailable"
    # Never invent a confidence when there is no model.
    assert body["confidence"] is None
    assert body["alternatives"] == []
    assert body["recommended_category"] == "cardio"
    assert "unavailable" in body["explanation"]


def test_fallback_is_safety_aware(client, no_model, recommender_payload):
    payload = {**recommender_payload, "fitness_goal": "mobility",
               "injury_constraint": "back_pain"}
    body = client.post("/api/v1/recommendations/predict", json=payload).json()
    # "back" is preferred for mobility but blocked by the back-pain constraint.
    assert body["recommended_category"] != "back"


def test_plan_still_returns_a_safe_structure(client, no_model, recommender_payload):
    body = client.post("/api/v1/recommendations/plan", json=recommender_payload).json()
    assert body["source"] == "rules_fallback"
    assert len(body["weekly_plan"]) == recommender_payload["workout_frequency_per_week"]
