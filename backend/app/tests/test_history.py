"""Saved recommendation history + workout session logging."""
from __future__ import annotations


def _save_recommendation(client, headers, payload, category="cardio"):
    response = client.post(
        "/api/v1/recommendations/history",
        json={
            "category": category,
            "source": "ml_model",
            "confidence": 0.81,
            "profile": payload,
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_save_and_list_recommendations(client, auth, recommender_payload):
    saved = _save_recommendation(client, auth["headers"], recommender_payload)
    assert saved["category"] == "cardio"
    assert saved["category_label"] == "Cardio"
    assert saved["user_id"] == auth["user"]["id"]

    listed = client.get("/api/v1/recommendations/history", headers=auth["headers"]).json()
    assert listed["total"] == 1
    assert listed["items"][0]["id"] == saved["id"]


def test_recommendation_history_filters_by_category(client, auth, recommender_payload):
    _save_recommendation(client, auth["headers"], recommender_payload, "cardio")
    _save_recommendation(client, auth["headers"], recommender_payload, "waist")

    cardio = client.get(
        "/api/v1/recommendations/history?category=cardio", headers=auth["headers"]
    ).json()
    assert cardio["total"] == 1
    assert cardio["items"][0]["category"] == "cardio"


def test_log_session_and_list(client, auth):
    created = client.post(
        "/api/v1/workouts/history",
        json={"category": "upper legs", "title": "Leg day", "duration_min": 50, "intensity": "high"},
        headers=auth["headers"],
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["duration_min"] == 50
    assert body["completed"] is True

    listed = client.get("/api/v1/workouts/history", headers=auth["headers"]).json()
    assert listed["total"] == 1
    assert listed["items"][0]["title"] == "Leg day"


def test_session_linked_to_owned_recommendation(client, auth, recommender_payload):
    saved = _save_recommendation(client, auth["headers"], recommender_payload)
    created = client.post(
        "/api/v1/workouts/history",
        json={
            "recommendation_id": saved["id"],
            "category": "cardio",
            "duration_min": 30,
        },
        headers=auth["headers"],
    )
    assert created.status_code == 201
    assert created.json()["recommendation_id"] == saved["id"]


def test_session_rejects_foreign_recommendation(client, auth, make_user, recommender_payload):
    other_headers, _ = make_user("other@example.com")
    saved = _save_recommendation(client, other_headers, recommender_payload)

    response = client.post(
        "/api/v1/workouts/history",
        json={"recommendation_id": saved["id"], "category": "cardio", "duration_min": 30},
        headers=auth["headers"],
    )
    assert response.status_code == 404


def test_history_requires_auth(client):
    assert client.get("/api/v1/workouts/history").status_code == 401
    assert client.get("/api/v1/recommendations/history").status_code == 401


def test_page_size_is_capped(client, auth):
    assert (
        client.get("/api/v1/workouts/history?page_size=100", headers=auth["headers"]).status_code
        == 422
    )
