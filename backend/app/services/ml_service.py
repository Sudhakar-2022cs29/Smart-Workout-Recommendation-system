"""Loads the trained model and produces model-driven recommendations.

The production model predicts ``P(rating >= 4)`` for a (user profile, exercise)
pair. To recommend a *category* we score the real exercise catalog per body
part and aggregate; the workout-category recommendation is therefore genuinely
driven by the trained model, not hardcoded.
"""
from __future__ import annotations

import json
import logging
import threading
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger("smartfit.ml")

MODEL_FILENAME = "preference_model.joblib"


class ModelUnavailableError(RuntimeError):
    """Raised when the trained model artifacts cannot be loaded."""


class MLService:
    """Thread-safe singleton wrapper around the persisted model artifacts."""

    _instance: "MLService | None" = None
    _lock = threading.Lock()

    def __init__(self, model_dir: Path) -> None:
        self.model_dir = Path(model_dir)
        self._pipeline: Any = None
        self._metadata: dict[str, Any] = {}
        self._catalog: dict[str, list[dict]] = {}
        self._category_stats: dict[str, dict] = {}
        self._load_error: str | None = None
        self._load()

    # -- construction -----------------------------------------------------
    @classmethod
    def get(cls, model_dir: Path | None = None) -> "MLService":
        with cls._lock:
            if cls._instance is None:
                if model_dir is None:
                    from app.core.config import get_settings

                    model_dir = get_settings().model_dir
                cls._instance = cls(model_dir)
            return cls._instance

    @classmethod
    def reset(cls) -> None:
        with cls._lock:
            cls._instance = None

    # -- loading ----------------------------------------------------------
    def _load(self) -> None:
        # Catalog / metadata / stats load independently of the pipeline so the
        # rules fallback can still use the real dataset exercise catalog.
        self._pipeline = None
        self._load_error = None
        try:
            catalog_path = self.model_dir / "exercise_catalog.json"
            if catalog_path.exists():
                self._catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            meta_path = self.model_dir / "model_metadata.json"
            if meta_path.exists():
                self._metadata = json.loads(meta_path.read_text(encoding="utf-8"))
            stats_path = self.model_dir / "category_stats.json"
            if stats_path.exists():
                self._category_stats = json.loads(stats_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to load catalog/metadata: %s", exc)

        model_path = self.model_dir / MODEL_FILENAME
        if not model_path.exists():
            self._load_error = (
                f"Model file not found at {model_path}. Run `python src/train.py`."
            )
            logger.error(self._load_error)
            return
        try:
            import joblib

            self._pipeline = joblib.load(model_path)
            logger.info(
                "Loaded preference model (%s) from %s",
                self._metadata.get("selected_model"),
                self.model_dir,
            )
        except Exception as exc:  # noqa: BLE001 - surface as unavailable
            self._pipeline = None
            self._load_error = f"Model file could not be loaded: {exc}"
            logger.error("Failed to load ML model: %s", exc)

    def reload(self) -> None:
        self._load()

    # -- status -----------------------------------------------------------
    @property
    def available(self) -> bool:
        return self._pipeline is not None

    @property
    def load_error(self) -> str | None:
        return self._load_error

    @property
    def metadata(self) -> dict[str, Any]:
        return self._metadata

    @property
    def catalog(self) -> dict[str, list[dict]]:
        return self._catalog

    @property
    def category_stats(self) -> dict[str, dict]:
        return self._category_stats

    def info(self) -> dict[str, Any]:
        meta = self._metadata or {}
        return {
            "available": self.available,
            "model_version": meta.get("model_version"),
            "selected_model": meta.get("selected_model"),
            "target": meta.get("target"),
            "positive_class_label": meta.get("positive_class_label"),
            "features": meta.get("features"),
            "classes": meta.get("classes"),
            "trained_at": meta.get("trained_at"),
            "n_training_samples": meta.get("n_training_samples"),
            "positive_rate": meta.get("positive_rate"),
            "metrics": meta.get("metrics"),
            "feature_importance": meta.get("feature_importance"),
            "category_stats": meta.get("category_stats"),
            "categories": sorted(self._catalog.keys()),
            "catalog_size": sum(len(v) for v in self._catalog.values()),
            "load_error": self._load_error,
            "disclaimer": meta.get("disclaimer"),
        }

    # -- prediction -------------------------------------------------------
    def _profile_row(self, profile: dict[str, Any]) -> dict[str, Any]:
        return {
            "age": profile.get("age"),
            "fitness_goal": str(profile.get("fitness_goal")),
            "experience_level": str(profile.get("experience_level")),
            "injury_constraint": str(profile.get("injury_constraint")),
        }

    def score_exercises(
        self, profile: dict[str, Any], category: str, top_k: int | None = None
    ) -> list[dict[str, Any]]:
        """Return the category's exercises ranked by predicted P(rating>=4)."""
        if not self.available:
            raise ModelUnavailableError(self._load_error or "Model unavailable")
        exercises = self._catalog.get(category)
        if not exercises:
            return []
        pool = exercises[:top_k] if top_k else exercises
        base = self._profile_row(profile)
        rows = [
            {**base, "bodyPart": category, "equipment": e["equipment"], "target_muscle": e["target_muscle"]}
            for e in pool
        ]
        frame = pd.DataFrame(rows)
        probs = self._pipeline.predict_proba(frame)[:, 1]
        ranked = []
        for exercise, prob in zip(pool, probs):
            ranked.append({**exercise, "score": float(prob)})
        ranked.sort(key=lambda item: item["score"], reverse=True)
        return ranked

    def category_scores(self, profile: dict[str, Any], top_k: int = 12) -> dict[str, float]:
        """Aggregate the model's per-exercise score into a per-category score."""
        scores: dict[str, float] = {}
        for category in self._catalog:
            ranked = self.score_exercises(profile, category, top_k=top_k)
            if ranked:
                scores[category] = float(sum(e["score"] for e in ranked) / len(ranked))
        return scores
