"""Model information + inference endpoint behaviour."""
from __future__ import annotations


def test_model_info_reports_real_artifacts(client):
    body = client.get("/api/v1/model/info").json()
    assert body["available"] is True
    assert body["selected_model"] == "RandomForestClassifier"
    assert body["target"] == "high_rating"
    assert body["positive_class_label"] == "rating >= 4"
    assert body["model_version"] == "1.0.0"
    assert body["catalog_size"] > 0
    assert "cardio" in body["categories"]
    assert body["load_error"] is None


def test_model_info_exposes_honest_metrics(client):
    metrics = client.get("/api/v1/model/info").json()["metrics"]
    holdout = metrics["holdout"]
    assert 0.0 < holdout["accuracy"] < 1.0
    assert 0.0 < holdout["f1_macro"] < 1.0
    assert holdout["n_test"] > 0
