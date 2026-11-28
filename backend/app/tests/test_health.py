"""Health and service-discovery endpoints."""
from __future__ import annotations


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["model_available"] is True
    assert body["model_version"]
    assert body["database_backend"] in {"mongomock", "mongodb", "mongomock-fallback"}


def test_versioned_health(client):
    assert client.get("/api/v1/health").status_code == 200


def test_root(client):
    body = client.get("/").json()
    assert body["app"]
    assert body["docs"] == "/docs"


def test_openapi_available(client):
    schema = client.get("/openapi.json").json()
    assert "/api/v1/recommendations/predict" in schema["paths"]
