"""Fitness profile persistence endpoints."""
from __future__ import annotations


def test_profile_requires_auth(client, profile_payload):
    assert client.get("/api/v1/profile").status_code == 401
    assert client.put("/api/v1/profile", json=profile_payload).status_code == 401


def test_get_profile_before_upsert_is_404(client, auth):
    assert client.get("/api/v1/profile", headers=auth["headers"]).status_code == 404


def test_upsert_then_fetch_profile(client, auth, profile_payload):
    created = client.put(
        "/api/v1/profile", json=profile_payload, headers=auth["headers"]
    )
    assert created.status_code == 200
    body = created.json()
    assert body["bmi"] == 25.3
    assert body["bmi_category"] == "above healthy range"
    assert body["fitness_goal"] == "muscle_gain"

    fetched = client.get("/api/v1/profile", headers=auth["headers"]).json()
    assert fetched["bmi"] == body["bmi"]
    assert fetched["weight_kg"] == 82


def test_upsert_is_idempotent(client, auth, profile_payload):
    client.put("/api/v1/profile", json=profile_payload, headers=auth["headers"])
    updated = {**profile_payload, "weight_kg": 70}
    body = client.put("/api/v1/profile", json=updated, headers=auth["headers"]).json()
    assert body["weight_kg"] == 70
    assert body["bmi"] == 21.6


def test_invalid_profile_rejected(client, auth, profile_payload):
    payload = {**profile_payload, "height_cm": 40}
    assert client.put("/api/v1/profile", json=payload, headers=auth["headers"]).status_code == 422
