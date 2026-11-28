"""Authentication flows: register, login, me, logout, token revocation."""
from __future__ import annotations


def test_register_returns_token_and_user(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "New.User@Example.com", "password": "password123", "full_name": "New User"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    # Email is normalised to lower case at the service layer.
    assert body["user"]["email"] == "new.user@example.com"
    assert body["user"]["full_name"] == "New User"


def test_duplicate_email_conflicts(client):
    payload = {"email": "dupe@example.com", "password": "password123", "full_name": "Dupe"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    assert client.post("/api/v1/auth/register", json=payload).status_code == 409


def test_register_rejects_short_password(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "short@example.com", "password": "123", "full_name": "Short"},
    )
    assert response.status_code == 422


def test_login_success_and_failure(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "login@example.com", "password": "password123", "full_name": "Log In"},
    )
    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "password123"},
    )
    assert ok.status_code == 200
    assert ok.json()["access_token"]

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "wrong-password"},
    )
    assert bad.status_code == 401


def test_me_requires_token(client, auth):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers=auth["headers"]).status_code == 200


def test_me_rejects_garbage_token(client):
    headers = {"Authorization": "Bearer not-a-real-token"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_logout_revokes_token(client, auth):
    assert client.post("/api/v1/auth/logout", headers=auth["headers"]).status_code == 200
    # The same token must no longer authenticate after logout.
    assert client.get("/api/v1/auth/me", headers=auth["headers"]).status_code == 401
