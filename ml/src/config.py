"""Shared paths and constants for the SmartFit AI ML pipeline."""
from __future__ import annotations

import os
from pathlib import Path

ML_DIR: Path = Path(__file__).resolve().parent.parent
DATASET_DIR: Path = ML_DIR / "dataset"
MODELS_DIR: Path = ML_DIR / "models"
REPORTS_DIR: Path = ML_DIR / "reports"
NOTEBOOKS_DIR: Path = ML_DIR / "notebooks"

DEFAULT_DATASET_NAME: str = "smart_workout_raw_dataset.csv"

# Columns that only carry decorative emoji / presentation information.
ICON_COLUMNS: list[str] = [
    "bodyPart_icon",
    "equipment_icon",
    "persona_icon",
    "injury_icon",
]

# Identifier / non-informative columns that must never be used as features.
ID_COLUMNS: list[str] = ["user_id", "user_name", "exercise_id", "exercise_name"]

RAW_CATEGORICAL_COLUMNS: list[str] = [
    "persona",
    "fitness_goal",
    "experience_level",
    "injury_constraint",
    "bodyPart",
    "equipment",
    "target_muscle",
]

# Minimum / maximum plausible human age. Anything outside is treated as missing.
AGE_MIN: float = 5.0
AGE_MAX: float = 100.0

# The rating column stores values on a 1-5 scale. Values outside are discarded.
RATING_MIN: float = 1.0
RATING_MAX: float = 5.0

# A "positive" interaction used for the preference model.
POSITIVE_RATING_THRESHOLD: float = 4.0

# --- Feature schema of the production (preference) model -------------------
# These are available at recommendation time: the user supplies the profile and
# the exercise content attributes come from the dataset catalog.
NUMERIC_FEATURES: list[str] = ["age"]
CATEGORICAL_FEATURES: list[str] = [
    "fitness_goal",
    "experience_level",
    "injury_constraint",
    "bodyPart",
    "equipment",
    "target_muscle",
]
PROFILE_FEATURES: list[str] = [
    "age",
    "fitness_goal",
    "experience_level",
    "injury_constraint",
]

# --- Category (workout focus) model ----------------------------------------
# The dataset has NO learnable link between a user's profile and the body part
# they train (verified in inspect_dataset.py). This target is trained only to
# document that finding, not to serve production predictions.
CATEGORY_TARGET: str = "bodyPart"

# --- Targets -----------------------------------------------------------------
PREFERENCE_TARGET: str = "high_rating"

MODEL_VERSION: str = "1.0.0"
RANDOM_STATE: int = 42


def dataset_path() -> Path:
    """Return the dataset path, allowing an environment override."""
    return Path(os.environ.get("DATASET_PATH", str(DATASET_DIR / DEFAULT_DATASET_NAME)))


def ensure_dirs() -> None:
    """Create the output directories if they do not exist."""
    for directory in (MODELS_DIR, REPORTS_DIR, NOTEBOOKS_DIR):
        directory.mkdir(parents=True, exist_ok=True)
