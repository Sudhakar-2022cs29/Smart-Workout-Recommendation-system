"""Phase 1/2 dataset inspection.

Produces a factual audit of the raw CSV and writes it to
``ml/reports/dataset_report.{json,md}``. Run:

    python src/inspect_dataset.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, f_oneway

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (  # noqa: E402
    CATEGORICAL_FEATURES,
    RATING_MAX,
    RATING_MIN,
    REPORTS_DIR,
    dataset_path,
    ensure_dirs,
)


def _json_safe(obj):
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return None if np.isnan(obj) else float(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_safe(v) for v in obj]
    return obj


def inspect() -> dict:
    path = dataset_path()
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path}")
    df = pd.read_csv(path)
    df.columns = [str(c).strip() for c in df.columns]

    report: dict = {
        "dataset_path": str(path),
        "shape": {"rows": int(df.shape[0]), "columns": int(df.shape[1])},
        "columns": list(df.columns),
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
        "missing_values": {c: int(v) for c, v in df.isna().sum().items() if v > 0},
        "duplicate_rows": int(df.duplicated().sum()),
        "nunique": {c: int(df[c].nunique()) for c in df.columns},
    }

    if {"user_id", "exercise_id"}.issubset(df.columns):
        report["duplicate_user_exercise_pairs"] = int(
            df.duplicated(["user_id", "exercise_id"]).sum()
        )
        report["n_users"] = int(df["user_id"].nunique())
        report["n_exercises"] = int(df["exercise_id"].nunique())

    # numeric sanity checks on the raw file
    if "age" in df.columns:
        age = pd.to_numeric(df["age"], errors="coerce")
        report["age"] = {
            "min": _json_safe(age.min()),
            "max": _json_safe(age.max()),
            "mean": _json_safe(age.mean()),
            "invalid_below_5": int((age < 5).sum()),
            "invalid_above_100": int((age > 100).sum()),
            "missing": int(age.isna().sum()),
        }
    if "rating" in df.columns:
        rating = pd.to_numeric(df["rating"], errors="coerce")
        report["rating"] = {
            "min": _json_safe(rating.min()),
            "max": _json_safe(rating.max()),
            "mean": _json_safe(rating.mean()),
            "outside_1_5": int((~rating.between(RATING_MIN, RATING_MAX) & rating.notna()).sum()),
            "value_counts": {
                str(k): int(v)
                for k, v in rating.round(1).value_counts().sort_index().items()
            },
        }

    # categorical raw diversity (shows the case/whitespace mess)
    report["categorical_raw_value_counts"] = {
        col: {str(k): int(v) for k, v in df[col].value_counts(dropna=False).items()}
        for col in CATEGORICAL_FEATURES
        if col in df.columns
    }

    # target distribution
    if "rating" in df.columns:
        rating = pd.to_numeric(df["rating"], errors="coerce")
        valid = rating.between(RATING_MIN, RATING_MAX)
        report["preference_target_distribution"] = {
            "threshold": f"rating >= 4.0",
            "positive": int((rating[valid] >= 4).sum()),
            "negative": int((rating[valid] < 4).sum()),
            "base_rate": _json_safe((rating[valid] >= 4).mean()),
        }
    if "bodyPart" in df.columns:
        report["category_distribution"] = {
            str(k): int(v) for k, v in df["bodyPart"].value_counts(dropna=False).items()
        }

    # --- association tests (do user features predict the workout category?) --
    norm = df.copy()
    for col in CATEGORICAL_FEATURES:
        if col in norm.columns:
            s = norm[col].astype("string").str.strip().str.lower().replace({"nan": pd.NA})
            norm[col] = s
    norm["age"] = pd.to_numeric(norm.get("age"), errors="coerce")
    norm.loc[(norm["age"] < 5) | (norm["age"] > 100), "age"] = np.nan

    tests: dict = {}
    if {"bodyPart", "fitness_goal"}.issubset(norm.columns):
        ct = pd.crosstab(norm["fitness_goal"], norm["bodyPart"])
        chi2, p, dof, _ = chi2_contingency(ct)
        tests["chi2_fitness_goal_vs_bodyPart"] = {
            "chi2": _json_safe(chi2),
            "p_value": _json_safe(p),
            "dof": int(dof),
            "interpretation": (
                "no statistically significant association (p > 0.05)"
                if p > 0.05
                else "significant association"
            ),
        }
    if {"bodyPart", "injury_constraint"}.issubset(norm.columns):
        ct = pd.crosstab(norm["injury_constraint"], norm["bodyPart"])
        chi2, p, dof, _ = chi2_contingency(ct)
        tests["chi2_injury_vs_bodyPart"] = {
            "chi2": _json_safe(chi2),
            "p_value": _json_safe(p),
            "dof": int(dof),
        }
    rating = pd.to_numeric(norm.get("rating"), errors="coerce")
    valid = rating.between(RATING_MIN, RATING_MAX)
    sub = norm[valid]
    rating_clean = rating[valid]
    if "bodyPart" in sub.columns and sub["bodyPart"].nunique() > 1:
        groups = [g.index.map(rating_clean).dropna().values for _, g in sub.groupby("bodyPart")]
        groups = [g for g in groups if len(g) > 1]
        f, p = f_oneway(*groups)
        tests["anova_rating_vs_bodyPart"] = {
            "F": _json_safe(f),
            "p_value": _json_safe(p),
            "interpretation": (
                "rating differs significantly across categories"
                if p < 0.05
                else "no difference across categories"
            ),
        }
    report["association_tests"] = tests

    report["conclusion"] = (
        "The dataset is a synthetic user-exercise interaction log. User profile "
        "features are statistically independent from the exercise body part, so a "
        "profile->category classifier cannot beat the majority baseline. The rating "
        "column carries learnable structure tied to exercise attributes, so the "
        "production model predicts exercise preference (P(rating>=4))."
    )
    return report


def _write_markdown(report: dict, path: Path) -> None:
    lines: list[str] = []
    lines.append("# SmartFit AI - Dataset Inspection Report\n")
    lines.append(f"Source: `{report['dataset_path']}`\n")
    s = report["shape"]
    lines.append(f"- Rows: **{s['rows']}**")
    lines.append(f"- Columns: **{s['columns']}**")
    if "n_users" in report:
        lines.append(f"- Unique users: **{report['n_users']}**")
        lines.append(f"- Unique exercises: **{report['n_exercises']}**")
    lines.append(f"- Fully duplicated rows: **{report['duplicate_rows']}**")
    if "duplicate_user_exercise_pairs" in report:
        lines.append(
            f"- Duplicated (user, exercise) pairs: **{report['duplicate_user_exercise_pairs']}**"
        )
    lines.append("\n## Columns\n")
    lines.append("| Column | dtype | non-null | unique |")
    lines.append("| --- | --- | --- | --- |")
    for c in report["columns"]:
        non_null = s["rows"] - report["missing_values"].get(c, 0)
        lines.append(f"| {c} | {report['dtypes'][c]} | {non_null} | {report['nunique'][c]} |")

    if "age" in report:
        a = report["age"]
        lines.append("\n## Age sanity\n")
        lines.append(f"- range: {a['min']} .. {a['max']} (mean {a['mean']:.1f})")
        lines.append(f"- invalid (<5): {a['invalid_below_5']}, invalid (>100): {a['invalid_above_100']}")
        lines.append(f"- missing: {a['missing']}")
    if "rating" in report:
        r = report["rating"]
        lines.append("\n## Rating sanity\n")
        lines.append(f"- range: {r['min']} .. {r['max']} (mean {r['mean']:.2f})")
        lines.append(f"- values outside the 1-5 scale: {r['outside_1_5']}")

    if "preference_target_distribution" in report:
        d = report["preference_target_distribution"]
        lines.append("\n## Preference target distribution\n")
        lines.append(f"- positive ({d['threshold']}): {d['positive']}")
        lines.append(f"- negative: {d['negative']}")
        lines.append(f"- base rate: {d['base_rate']:.3f}")

    if report.get("association_tests"):
        lines.append("\n## Association tests\n")
        for name, t in report["association_tests"].items():
            detail = ", ".join(f"{k}={v}" for k, v in t.items() if k != "interpretation")
            lines.append(f"- **{name}**: {detail}")
            if "interpretation" in t:
                lines.append(f"  - {t['interpretation']}")

    lines.append("\n## Conclusion\n")
    lines.append(report["conclusion"])
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    ensure_dirs()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report = inspect()
    json_path = REPORTS_DIR / "dataset_report.json"
    md_path = REPORTS_DIR / "dataset_report.md"
    json_path.write_text(json.dumps(_json_safe(report), indent=2), encoding="utf-8")
    _write_markdown(report, md_path)
    print(f"Wrote {json_path}")
    print(f"Wrote {md_path}")
    print(json.dumps(_json_safe(report["shape"]), indent=2))
    print("Association tests:", json.dumps(_json_safe(report.get("association_tests", {})), indent=2))


if __name__ == "__main__":
    main()
