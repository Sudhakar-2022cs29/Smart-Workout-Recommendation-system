"""Data loading and cleaning for the SmartFit AI dataset.

The raw dataset is a user-exercise interaction table: every row pairs a user
profile with an exercise and stores the rating the user gave it. Cleaning is
deliberately conservative so that the audit trail in ``reports/`` reflects the
real data quality issues rather than hiding them.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from config import (
    AGE_MAX,
    AGE_MIN,
    CATEGORICAL_FEATURES,
    ICON_COLUMNS,
    POSITIVE_RATING_THRESHOLD,
    RATING_MAX,
    RATING_MIN,
    RAW_CATEGORICAL_COLUMNS,
)


@dataclass
class CleaningReport:
    """Structured record of what cleaning changed."""

    original_rows: int = 0
    original_columns: int = 0
    dropped_icon_columns: list[str] = field(default_factory=list)
    duplicate_rows_removed: int = 0
    duplicate_pairs_removed: int = 0
    invalid_rating_rows: int = 0
    invalid_age_values: int = 0
    final_rows: int = 0
    missing_after_cleaning: dict[str, int] = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "original_rows": self.original_rows,
            "original_columns": self.original_columns,
            "dropped_icon_columns": self.dropped_icon_columns,
            "duplicate_rows_removed": self.duplicate_rows_removed,
            "duplicate_user_exercise_pairs_removed": self.duplicate_pairs_removed,
            "invalid_rating_rows_removed": self.invalid_rating_rows,
            "invalid_age_values_masked": self.invalid_age_values,
            "final_rows": self.final_rows,
            "missing_after_cleaning": self.missing_after_cleaning,
        }


def load_raw(path) -> pd.DataFrame:
    """Load the raw CSV, stripping whitespace from column names."""
    df = pd.read_csv(path)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _normalise_categoricals(df: pd.DataFrame) -> None:
    """Lower-case, strip and NA-ify placeholder strings in-place."""
    for col in RAW_CATEGORICAL_COLUMNS:
        if col not in df.columns:
            continue
        series = df[col].astype("string").str.strip().str.lower()
        series = series.replace({"": pd.NA, "nan": pd.NA, "none": "none"})
        df[col] = series


def clean_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Apply conservative cleaning and return ``(clean_df, report)``.

    Steps
    -----
    1. Drop decorative icon columns.
    2. Normalise categorical text (case / whitespace / ``"nan"`` tokens).
    3. Coerce ``age`` to numeric and mask physically impossible values.
    4. Keep only ratings within the documented 1-5 scale.
    5. Remove exact duplicate rows and duplicate ``(user_id, exercise_id)`` pairs.
    6. Derive the binary preference target ``high_rating``.
    """
    report = CleaningReport(original_rows=len(df), original_columns=df.shape[1])
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    # 1. icon columns
    icon_cols = [c for c in ICON_COLUMNS if c in df.columns]
    df = df.drop(columns=icon_cols)
    report.dropped_icon_columns = icon_cols

    # 2. categoricals
    _normalise_categoricals(df)

    # 3. age
    if "age" in df.columns:
        df["age"] = pd.to_numeric(df["age"], errors="coerce")
        invalid_age = (df["age"] < AGE_MIN) | (df["age"] > AGE_MAX)
        report.invalid_age_values = int(invalid_age.sum())
        df.loc[invalid_age, "age"] = np.nan

    # 4. rating
    if "rating" in df.columns:
        df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
        valid_rating = df["rating"].between(RATING_MIN, RATING_MAX)
        report.invalid_rating_rows = int((~valid_rating).sum())
        df = df[valid_rating | df["rating"].isna()].reset_index(drop=True)
        df["rating_valid"] = df["rating"].between(RATING_MIN, RATING_MAX)

    # 5. duplicates
    before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    report.duplicate_rows_removed = before - len(df)

    before = len(df)
    if {"user_id", "exercise_id"}.issubset(df.columns):
        df = df.drop_duplicates(subset=["user_id", "exercise_id"], keep="first").reset_index(
            drop=True
        )
    report.duplicate_pairs_removed = before - len(df)

    # 6. target
    df["high_rating"] = (df["rating"] >= POSITIVE_RATING_THRESHOLD).astype("Int64")

    # Fill categorical feature NAs with an explicit "unknown" bucket so the
    # model can learn from missingness instead of dropping 2% of rows.
    for col in CATEGORICAL_FEATURES:
        if col in df.columns:
            df[col] = df[col].astype("string").fillna("unknown")

    report.final_rows = len(df)
    report.missing_after_cleaning = {
        c: int(df[c].isna().sum()) for c in df.columns if df[c].isna().any()
    }
    return df, report


def build_feature_frame(df: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    """Select and coerce the requested feature columns."""
    frame = df[features].copy()
    if "age" in frame.columns:
        frame["age"] = pd.to_numeric(frame["age"], errors="coerce")
    for col in frame.columns:
        if col != "age":
            frame[col] = frame[col].astype("string").fillna("unknown")
    return frame
