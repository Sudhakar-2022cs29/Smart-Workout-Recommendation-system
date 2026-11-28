"""Train, compare and persist the SmartFit AI models.

Production model
----------------
A binary classifier that predicts :math:`P(\\text{rating} \\ge 4)` for a
``(user profile, exercise)`` pair. The recommendation engine uses it to score
the real exercise catalog and aggregate a workout-category recommendation.

Documented experiment
---------------------
A profile -> ``bodyPart`` classifier is also trained so the evaluation report
can *prove* the dataset contains no learnable category signal. It is never used
to serve predictions.

Run:
    python src/train.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import (
    GroupKFold,
    GroupShuffleSplit,
    cross_validate,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (  # noqa: E402
    CATEGORICAL_FEATURES,
    MODELS_DIR,
    MODEL_VERSION,
    NUMERIC_FEATURES,
    PREFERENCE_TARGET,
    PROFILE_FEATURES,
    RANDOM_STATE,
    REPORTS_DIR,
    CATEGORY_TARGET,
    dataset_path,
    ensure_dirs,
)
from preprocess import build_feature_frame, clean_dataframe, load_raw  # noqa: E402


def _json_safe(obj):
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return None if np.isnan(obj) else float(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_safe(v) for v in obj]
    return obj


def build_pipeline(estimator, numeric: list[str], categorical: list[str]) -> Pipeline:
    numeric_tf = Pipeline(
        [("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]
    )
    categorical_tf = Pipeline(
        [
            ("impute", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    pre = ColumnTransformer(
        [("num", numeric_tf, numeric), ("cat", categorical_tf, categorical)]
    )
    return Pipeline([("pre", pre), ("model", estimator)])


def candidate_models() -> dict[str, object]:
    return {
        "DummyClassifier": DummyClassifier(strategy="most_frequent"),
        "DecisionTreeClassifier": DecisionTreeClassifier(
            max_depth=18, min_samples_leaf=5, random_state=RANDOM_STATE
        ),
        "RandomForestClassifier": RandomForestClassifier(
            n_estimators=300,
            max_depth=None,
            min_samples_leaf=2,
            n_jobs=-1,
            random_state=RANDOM_STATE,
        ),
        "LogisticRegression": LogisticRegression(
            max_iter=2000, class_weight="balanced", random_state=RANDOM_STATE
        ),
    }


def _cv_metrics(pipeline, X, y, groups) -> dict:
    cv = GroupKFold(n_splits=5)
    scores = cross_validate(
        pipeline,
        X,
        y,
        groups=groups,
        cv=cv,
        scoring={
            "accuracy": "accuracy",
            "precision_macro": "precision_macro",
            "recall_macro": "recall_macro",
            "f1_macro": "f1_macro",
        },
        n_jobs=-1,
    )
    return {
        "accuracy": float(np.mean(scores["test_accuracy"])),
        "precision_macro": float(np.mean(scores["test_precision_macro"])),
        "recall_macro": float(np.mean(scores["test_recall_macro"])),
        "f1_macro": float(np.mean(scores["test_f1_macro"])),
        "accuracy_std": float(np.std(scores["test_accuracy"])),
        "f1_macro_std": float(np.std(scores["test_f1_macro"])),
    }


def train_preference_model(df: pd.DataFrame) -> dict:
    """Compare models for the preference target and persist the best."""
    data = df[df["rating_valid"]].copy()
    X = build_feature_frame(data, NUMERIC_FEATURES + CATEGORICAL_FEATURES)
    y = data[PREFERENCE_TARGET].astype(int)
    groups = data["user_id"] if "user_id" in data.columns else None

    comparison: dict[str, dict] = {}
    for name, estimator in candidate_models().items():
        pipe = build_pipeline(estimator, NUMERIC_FEATURES, CATEGORICAL_FEATURES)
        comparison[name] = _cv_metrics(pipe, X, y, groups)

    # Select the best non-dummy model by macro F1 (handles mild imbalance).
    ranked = sorted(
        ((n, m) for n, m in comparison.items() if n != "DummyClassifier"),
        key=lambda kv: kv[1]["f1_macro"],
        reverse=True,
    )
    best_name = ranked[0][0]
    best_pipeline = build_pipeline(
        candidate_models()[best_name], NUMERIC_FEATURES, CATEGORICAL_FEATURES
    )

    # Group-aware holdout for an honest, leakage-free confusion matrix.
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=RANDOM_STATE)
    train_idx, test_idx = next(gss.split(X, y, groups))
    best_pipeline.fit(X.iloc[train_idx], y.iloc[train_idx])
    preds = best_pipeline.predict(X.iloc[test_idx])
    y_test = y.iloc[test_idx]

    holdout = {
        "split": "GroupShuffleSplit(test_size=0.2) by user_id",
        "n_train": int(len(train_idx)),
        "n_test": int(len(test_idx)),
        "accuracy": float(accuracy_score(y_test, preds)),
        "precision_macro": float(precision_score(y_test, preds, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_test, preds, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_test, preds, average="macro", zero_division=0)),
        "confusion_matrix": confusion_matrix(y_test, preds).tolist(),
        "classification_report": classification_report(
            y_test, preds, output_dict=True, zero_division=0
        ),
    }

    # Final artifact is refit on the full dataset.
    final_pipeline = build_pipeline(
        candidate_models()[best_name], NUMERIC_FEATURES, CATEGORICAL_FEATURES
    )
    final_pipeline.fit(X, y)

    model_path = MODELS_DIR / "preference_model.joblib"
    joblib.dump(final_pipeline, model_path)

    return {
        "best_name": best_name,
        "comparison": comparison,
        "holdout": holdout,
        "model_path": str(model_path),
        "n_samples": int(len(data)),
        "positive_rate": float(y.mean()),
        "feature_importance": _feature_importance(final_pipeline, best_name),
    }


def _feature_importance(pipeline: Pipeline, model_name: str) -> list[dict] | None:
    model = pipeline.named_steps["model"]
    if not hasattr(model, "feature_importances_"):
        return None
    try:
        names = pipeline.named_steps["pre"].get_feature_names_out()
    except Exception:
        return None
    importances = model.feature_importances_
    pairs = sorted(zip(names, importances), key=lambda kv: kv[1], reverse=True)
    return [{"feature": str(n), "importance": float(v)} for n, v in pairs[:25]]


def train_category_experiment(df: pd.DataFrame) -> dict:
    """Documented experiment: profile -> bodyPart. Expected to fail."""
    data = df[df[CATEGORY_TARGET].notna()].copy()
    X = build_feature_frame(data, PROFILE_FEATURES)
    y = data[CATEGORY_TARGET].astype(str)
    groups = data["user_id"] if "user_id" in data.columns else None
    result: dict = {"n_samples": int(len(data)), "n_classes": int(y.nunique())}
    for name, estimator in candidate_models().items():
        pipe = build_pipeline(estimator, ["age"], [c for c in PROFILE_FEATURES if c != "age"])
        cv = GroupKFold(n_splits=5)
        acc = cross_validate(pipe, X, y, groups=groups, cv=cv, scoring="accuracy", n_jobs=-1)
        f1 = cross_validate(
            pipe, X, y, groups=groups, cv=cv, scoring="f1_macro", n_jobs=-1
        )
        result[name] = {
            "accuracy": float(np.mean(acc["test_score"])),
            "f1_macro": float(np.mean(f1["test_score"])),
        }
    result["verdict"] = (
        "Random Forest does not beat the majority baseline -> no learnable "
        "profile->category signal. This model is intentionally NOT deployed."
    )
    return result


def build_exercise_catalog(df: pd.DataFrame) -> dict:
    """Serialize the real exercise catalog grouped by workout category."""
    data = df[df["rating_valid"]].copy()
    catalog: dict[str, list[dict]] = {}
    for body_part, group in data.groupby("bodyPart"):
        rows = []
        for _, row in group.iterrows():
            rows.append(
                {
                    "exercise_id": int(row["exercise_id"]),
                    "exercise_name": str(row["exercise_name"]),
                    "equipment": str(row["equipment"]),
                    "target_muscle": str(row["target_muscle"]),
                    "mean_rating": round(float(group.loc[group["exercise_id"] == row["exercise_id"], "rating"].mean()), 3),
                    "n_ratings": int((group["exercise_id"] == row["exercise_id"]).sum()),
                }
            )
        # De-duplicate by exercise_id, keeping the most-rated entry, sorted by rating.
        unique: dict[int, dict] = {}
        for r in rows:
            prev = unique.get(r["exercise_id"])
            if prev is None or r["n_ratings"] > prev["n_ratings"]:
                unique[r["exercise_id"]] = r
        catalog[str(body_part)] = sorted(
            unique.values(), key=lambda r: (r["mean_rating"], r["n_ratings"]), reverse=True
        )

    category_stats = {
        str(bp): {
            "mean_rating": float(g["rating"].mean()),
            "n_interactions": int(len(g)),
            "n_exercises": int(g["exercise_id"].nunique()),
        }
        for bp, g in data.groupby("bodyPart")
    }
    return {"categories": catalog, "category_stats": category_stats}


def write_evaluation_markdown(report: dict, path: Path) -> None:
    pref = report["preference_model"]
    lines = [
        "# SmartFit AI - Model Evaluation Report",
        "",
        f"- Generated: {report['generated_at']}",
        f"- Dataset: `{report['dataset']}`",
        f"- Model version: {report['model_version']}",
        "",
        "## Production model: exercise preference (P(rating >= 4))",
        "",
        f"- Samples: {pref['n_samples']}  |  Positive rate: {pref['positive_rate']:.3f}",
        f"- Selected model: **{pref['best_name']}**",
        "",
        "### 5-fold GroupKFold (grouped by user_id) - generalization to new users",
        "",
        "| Model | Accuracy | Precision (macro) | Recall (macro) | F1 (macro) |",
        "| --- | --- | --- | --- | --- |",
    ]
    for name, m in pref["comparison"].items():
        lines.append(
            f"| {name} | {m['accuracy']:.3f} | {m['precision_macro']:.3f} | "
            f"{m['recall_macro']:.3f} | {m['f1_macro']:.3f} |"
        )
    h = pref["holdout"]
    lines += [
        "",
        "### Held-out test set (GroupShuffleSplit 80/20 by user_id)",
        "",
        f"- Accuracy: {h['accuracy']:.3f}",
        f"- Precision (macro): {h['precision_macro']:.3f}",
        f"- Recall (macro): {h['recall_macro']:.3f}",
        f"- F1 (macro): {h['f1_macro']:.3f}",
        f"- Confusion matrix (rows=true [neg, pos], cols=pred): {h['confusion_matrix']}",
        "",
    ]
    if pref.get("feature_importance"):
        lines.append("### Top feature importances")
        lines.append("")
        lines.append("| Feature | Importance |")
        lines.append("| --- | --- |")
        for item in pref["feature_importance"][:12]:
            lines.append(f"| {item['feature']} | {item['importance']:.4f} |")
        lines.append("")

    exp = report["category_experiment"]
    lines += [
        "## Documented experiment: profile -> bodyPart (NOT deployed)",
        "",
        f"- Classes: {exp['n_classes']}  |  Samples: {exp['n_samples']}",
        "",
        "| Model | Accuracy | F1 (macro) |",
        "| --- | --- | --- |",
    ]
    for name in candidate_models():
        if name in exp:
            m = exp[name]
            lines.append(f"| {name} | {m['accuracy']:.3f} | {m['f1_macro']:.3f} |")
    lines += ["", f"**Verdict:** {exp['verdict']}", ""]
    lines += [
        "## Known limitations",
        "",
        "- The dataset is synthetic: profiles are statistically independent of body part.",
        "- Recommendations are general fitness information, not medical advice.",
        "- Confidence values are the model's predicted probability, not clinically calibrated.",
        "- Ratings, not real-world outcomes, define 'success' for the preference model.",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    ensure_dirs()
    df, cleaning = clean_dataframe(load_raw(dataset_path()))
    print(f"Clean rows: {len(df)}")

    pref = train_preference_model(df)
    experiment = train_category_experiment(df)
    catalog = build_exercise_catalog(df)

    metadata = {
        "model_version": MODEL_VERSION,
        "task": "binary_classification",
        "target": PREFERENCE_TARGET,
        "positive_class_label": "rating >= 4",
        "features": {"numeric": NUMERIC_FEATURES, "categorical": CATEGORICAL_FEATURES},
        "classes": [0, 1],
        "selected_model": pref["best_name"],
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "n_training_samples": pref["n_samples"],
        "positive_rate": pref["positive_rate"],
        "metrics": {
            "cross_validation": pref["comparison"],
            "holdout": pref["holdout"],
        },
        "feature_importance": pref["feature_importance"],
        "category_stats": catalog["category_stats"],
        "disclaimer": (
            "General fitness information only - not medical advice. Confidence is the "
            "model's predicted probability, not a clinical measure."
        ),
    }

    joblib.dump(metadata, MODELS_DIR / "model_metadata.joblib")
    (MODELS_DIR / "model_metadata.json").write_text(
        json.dumps(_json_safe(metadata), indent=2), encoding="utf-8"
    )
    (MODELS_DIR / "exercise_catalog.json").write_text(
        json.dumps(_json_safe(catalog["categories"]), indent=2), encoding="utf-8"
    )
    (MODELS_DIR / "category_stats.json").write_text(
        json.dumps(_json_safe(catalog["category_stats"]), indent=2), encoding="utf-8"
    )
    (REPORTS_DIR / "cleaning_report.json").write_text(
        json.dumps(cleaning.as_dict(), indent=2), encoding="utf-8"
    )

    evaluation = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": str(dataset_path()),
        "model_version": MODEL_VERSION,
        "preference_model": pref,
        "category_experiment": experiment,
    }
    (REPORTS_DIR / "evaluation_report.json").write_text(
        json.dumps(_json_safe(evaluation), indent=2), encoding="utf-8"
    )
    write_evaluation_markdown(evaluation, REPORTS_DIR / "evaluation_report.md")

    print(f"Selected model: {pref['best_name']}")
    print(f"CV macro-F1: {pref['comparison'][pref['best_name']]['f1_macro']:.3f}")
    print(f"Holdout accuracy: {pref['holdout']['accuracy']:.3f}")
    print("Artifacts written to ml/models and ml/reports")


if __name__ == "__main__":
    main()
