"""Recommendation prediction and weekly-plan endpoints."""
from __future__ import annotations


def test_predict_returns_model_driven_category(client, recommender_payload):
    response = client.post("/api/v1/recommendations/predict", json=recommender_payload)
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "ml_model"
    assert body["model_version"] == "1.0.0"
    assert body["recommended_category"]
    assert body["recommended_category_label"]
    assert 0.0 <= body["confidence"] <= 1.0
    assert body["confidence"] is not None
    assert len(body["alternatives"]) > 0
    assert body["safety_notice"]
    # BMI is derived from real height/weight input, never fabricated.
    assert body["bmi"]["value"] == round(82 / (1.8 ** 2), 1)
    assert body["bmi"]["category"]


def test_predict_without_height_weight_has_no_bmi(client, recommender_payload):
    payload = {k: v for k, v in recommender_payload.items() if k not in {"height_cm", "weight_kg"}}
    body = client.post("/api/v1/recommendations/predict", json=payload).json()
    assert body["bmi"] == {"value": None, "category": None}


def test_predict_respects_injury_safety_filter(client, recommender_payload):
    payload = {**recommender_payload, "injury_constraint": "shoulder_injury"}
    body = client.post("/api/v1/recommendations/predict", json=payload).json()
    assert body["recommended_category"] != "shoulders"


def test_predict_rejects_out_of_range_age(client, recommender_payload):
    payload = {**recommender_payload, "age": 5}
    assert client.post("/api/v1/recommendations/predict", json=payload).status_code == 422


def test_predict_rejects_unknown_goal(client, recommender_payload):
    payload = {**recommender_payload, "fitness_goal": "become_a_wizard"}
    assert client.post("/api/v1/recommendations/predict", json=payload).status_code == 422


def test_plan_builds_requested_number_of_days(client, recommender_payload):
    response = client.post("/api/v1/recommendations/plan", json=recommender_payload)
    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["days_per_week"] == 4
    assert len(body["weekly_plan"]) == 4
    assert body["summary"]["estimated_weekly_minutes"] == 45 * 4
    for day in body["weekly_plan"]:
        assert day["focus"] == body["recommended_category_label"]
        assert day["duration_min"] == 45
        assert len(day["exercises"]) > 0
        for exercise in day["exercises"]:
            assert exercise["name"]
            assert exercise["sets"] >= 1
            assert exercise["instructions"]


def test_plan_uses_documented_volume_rules(client, recommender_payload):
    payload = {**recommender_payload, "experience_level": "advanced",
               "fitness_goal": "muscle_gain"}
    body = client.post("/api/v1/recommendations/plan", json=payload).json()
    exercise = body["weekly_plan"][0]["exercises"][0]
    assert exercise["sets"] == 4
    assert exercise["reps"] == "8-12"
    assert exercise["rest_seconds"] == 90
