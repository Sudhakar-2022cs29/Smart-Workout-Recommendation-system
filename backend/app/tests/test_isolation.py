"""Per-user data isolation: one user can never read another user's records."""
from __future__ import annotations


def _log(client, headers, duration, category="cardio"):
    response = client.post(
        "/api/v1/workouts/history",
        json={"category": category, "duration_min": duration, "title": "Session"},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_sessions_are_isolated_between_users(client, make_user):
    alice, _ = make_user("alice@example.com")
    bob, _ = make_user("bob@example.com")

    _log(client, alice, 40)
    _log(client, bob, 15)

    alice_history = client.get("/api/v1/workouts/history", headers=alice).json()
    bob_history = client.get("/api/v1/workouts/history", headers=bob).json()

    assert alice_history["total"] == 1
    assert alice_history["items"][0]["duration_min"] == 40
    assert bob_history["total"] == 1
    assert bob_history["items"][0]["duration_min"] == 15


def test_analytics_are_isolated_between_users(client, make_user):
    alice, _ = make_user("analytics-a@example.com")
    bob, _ = make_user("analytics-b@example.com")

    _log(client, alice, 60)
    _log(client, alice, 30)

    alice_summary = client.get("/api/v1/analytics/summary", headers=alice).json()
    bob_summary = client.get("/api/v1/analytics/summary", headers=bob).json()

    assert alice_summary["total_sessions"] == 2
    assert alice_summary["total_minutes"] == 90
    assert bob_summary["total_sessions"] == 0
    assert bob_summary["has_data"] is False
