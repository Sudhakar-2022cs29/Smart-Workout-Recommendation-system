"""Re-load the persisted model and reproduce its evaluation metrics.

This verifies the saved artifact is usable and writes a confusion-matrix figure
to ``ml/reports/``.

Run:
    python src/evaluate.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import ConfusionMatrixDisplay  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (  # noqa: E402
    CATEGORICAL_FEATURES,
    MODELS_DIR,
    NUMERIC_FEATURES,
    PREFERENCE_TARGET,
    RANDOM_STATE,
    REPORTS_DIR,
    dataset_path,
)
from preprocess import build_feature_frame, clean_dataframe, load_raw  # noqa: E402
from sklearn.base import clone  # noqa: E402
from sklearn.model_selection import GroupShuffleSplit  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


def main() -> None:
    model_path = MODELS_DIR / "preference_model.joblib"
    if not model_path.exists():
        raise SystemExit("Model not found. Run `python src/train.py` first.")

    pipeline = joblib.load(model_path)
    df, _ = clean_dataframe(load_raw(dataset_path()))
    data = df[df["rating_valid"]].copy()
    X = build_feature_frame(data, NUMERIC_FEATURES + CATEGORICAL_FEATURES)
    y = data[PREFERENCE_TARGET].astype(int)
    groups = data["user_id"]

    # The saved artifact is refit on the full dataset, so we must clone it and
    # refit on the training split only - otherwise this "holdout" score would be
    # contaminated by rows the artifact already saw during training.
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=RANDOM_STATE)
    train_idx, test_idx = next(gss.split(X, y, groups))
    holdout_model = clone(pipeline)
    holdout_model.fit(X.iloc[train_idx], y.iloc[train_idx])
    preds = holdout_model.predict(X.iloc[test_idx])
    y_test = y.iloc[test_idx]

    metrics = {
        "n_test": int(len(y_test)),
        "accuracy": float(accuracy_score(y_test, preds)),
        "precision_macro": float(precision_score(y_test, preds, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_test, preds, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_test, preds, average="macro", zero_division=0)),
        "confusion_matrix": confusion_matrix(y_test, preds).tolist(),
        "classification_report": classification_report(
            y_test, preds, output_dict=True, zero_division=0
        ),
    }

    cm = np.asarray(metrics["confusion_matrix"])
    fig, ax = plt.subplots(figsize=(5, 4))
    ConfusionMatrixDisplay(cm, display_labels=["rating<4", "rating>=4"]).plot(
        ax=ax, cmap="Greens", colorbar=False
    )
    ax.set_title("SmartFit AI - preference model (holdout)")
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "confusion_matrix.png", dpi=130)
    plt.close(fig)

    (REPORTS_DIR / "evaluate_rerun.json").write_text(
        json.dumps(metrics, indent=2), encoding="utf-8"
    )
    print(json.dumps({k: v for k, v in metrics.items() if k != "classification_report"}, indent=2))
    print(f"Saved confusion matrix to {REPORTS_DIR / 'confusion_matrix.png'}")


if __name__ == "__main__":
    main()
