"""Analytics summary derived purely from stored records."""
from __future__ import annotations


def test_empty_analytics_has_no_fabricated_data(client, auth):
    body = client.get("/api/v1/analytics/summary", headers=auth["headers"]).json()
    assert body["has_data"] is False
    assert body["total_sessions"] == 0
    assert body["total_minutes"] == 0
    assert body["weekly_frequency"] == []
    assert body["category_breakdown"] == []
    assert "does not fabricate" in body["note"]


def test_analytics_aggregates_real_sessions(client, auth):
    headers = auth["headers"]
    for category, minutes in [("cardio", 30), ("cardio", 20), ("upper legs", 50)]:
        client.post(
            "/api/v1/workouts/history",
            json={"category": category, "duration_min": minutes, "calories_burned": 200.0,
                  "calories_estimated": False},
            headers=headers,
        )

    body = client.get("/api/v1/analytics/summary", headers=headers).json()
    assert body["has_data"] is True
    assert body["total_sessions"] == 3
    assert body["total_minutes"] == 100
    assert body["average_session_minutes"] == 33.3
    # Calories are summed only from provided values, never estimated.
    assert body["total_calories"] == 600.0
    assert body["calories_records"] == 3

    breakdown = {row["category"]: row for row in body["category_breakdown"]}
    assert breakdown["cardio"]["sessions"] == 2
    assert breakdown["cardio"]["minutes"] == 50
    assert breakdown["upper legs"]["minutes"] == 50

    # The trend window covers the requested number of days.
    assert len(body["duration_trend"]) == 30
    assert len(body["weekly_frequency"]) == 8


def test_analytics_counts_saved_recommendations(client, auth, recommender_payload):
    client.post(
        "/api/v1/recommendations/history",
        json={"category": "cardio", "source": "ml_model", "confidence": 0.8,
              "profile": recommender_payload},
        headers=auth["headers"],
    )
    body = client.get("/api/v1/analytics/summary", headers=auth["headers"]).json()
    assert body["recommendations_count"] == 1


def test_analytics_requires_auth(client):
    assert client.get("/api/v1/analytics/summary").status_code == 401
