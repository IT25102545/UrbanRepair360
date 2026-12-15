"""IT25102546 Fonseka — Logistic Regression on quality + GPS-missing features.

Fits on frozen train eval-primary only. Selects by val macro-F1. Test is scored once
for the winning variety. Does not use gps_lat/gps_lon (would invent US coordinates).
Does not use width/height (Roboflow size artefact).
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    f1_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from urbanrepair360.config import artifacts_dir, load_config, official_split_path
from urbanrepair360.tables import normalize_index

QUALITY_COLS = [
    "brightness_mean",
    "dark_frac",
    "laplacian_var",
    "content_frac",
    "overlay_score",
]
GPS_COL = "gps_missing"
OVERLAY_COL = "overlay_flag"

# Manual varieties for the viva table (GridSearch is extra).
VARIETIES = [
    {"name": "A_quality_C1", "use_gps": False, "C": 1.0, "class_weight": None, "sample_weight": False},
    {"name": "B_quality_gps_C1", "use_gps": True, "C": 1.0, "class_weight": None, "sample_weight": False},
    {"name": "C_quality_gps_C1_balanced", "use_gps": True, "C": 1.0, "class_weight": "balanced", "sample_weight": False},
    {"name": "D_quality_gps_C0.1_balanced", "use_gps": True, "C": 0.1, "class_weight": "balanced", "sample_weight": False},
    {"name": "E_quality_gps_C10_balanced", "use_gps": True, "C": 10.0, "class_weight": "balanced", "sample_weight": False},
    {"name": "F_quality_gps_C1_balanced_sw", "use_gps": True, "C": 1.0, "class_weight": "balanced", "sample_weight": True},
]


def _split_mask(df: pd.DataFrame, split: str) -> pd.Series:
    return (df["split"] == split) & df["eval_primary"]


def _prepare(df: pd.DataFrame) -> pd.DataFrame:
    out = normalize_index(df)
    out["gps_missing"] = (~out["gps_in_filename"].fillna(False).astype(bool)).astype(int)
    out["overlay_flag"] = out["has_detector_overlay"].fillna(False).astype(bool).astype(int)
    for col in QUALITY_COLS:
        out[col] = pd.to_numeric(out[col], errors="coerce")
    return out


def _feature_cols(use_gps: bool) -> list[str]:
    cols = QUALITY_COLS + [OVERLAY_COL]
    if use_gps:
        cols = cols + [GPS_COL]
    return cols


def _xy(
    frame: pd.DataFrame,
    use_gps: bool,
    fill: pd.Series | None = None,
) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    cols = _feature_cols(use_gps)
    x = frame[cols].copy()
    med = fill if fill is not None else x.median(numeric_only=True)
    x = x.fillna(med)
    y = frame["class_slug"].astype(str)
    return x, y, med


def _clf(C: float, class_weight: str | None) -> Pipeline:
    return Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "lr",
                LogisticRegression(
                    C=float(C),
                    class_weight=class_weight,
                    max_iter=2000,
                    solver="lbfgs",
                    random_state=int(load_config()["project"]["seed"]),
                ),
            ),
        ]
    )


def _scores(y_true, y_pred, labels: list[str]) -> dict:
    return {
        "macro_f1": float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "n": int(len(y_true)),
    }


def run_fonseka_logreg() -> dict:
    cfg = load_config()
    seed = int(cfg["project"]["seed"])
    labels = [c["slug"] for c in cfg["classes"]]
    df = _prepare(pd.read_csv(official_split_path()))

    train = df.loc[_split_mask(df, "train")].copy()
    val = df.loc[_split_mask(df, "val")].copy()
    test = df.loc[_split_mask(df, "test")].copy()
    if train.empty or val.empty or test.empty:
        raise RuntimeError("Frozen split is missing train/val/test eval_primary rows.")

    rows = []
    fitted: dict[str, Pipeline] = {}
    fills: dict[str, pd.Series] = {}

    for spec in VARIETIES:
        x_tr, y_tr, med = _xy(train, spec["use_gps"])
        x_va, y_va, _ = _xy(val, spec["use_gps"], fill=med)
        fills[spec["name"]] = med
        model = _clf(spec["C"], spec["class_weight"])
        fit_kw = {}
        if spec["sample_weight"]:
            w = pd.to_numeric(train["train_sample_weight"], errors="coerce").fillna(1.0).to_numpy()
            fit_kw["lr__sample_weight"] = w
        model.fit(x_tr, y_tr, **fit_kw)
        pred_tr = model.predict(x_tr)
        pred_va = model.predict(x_va)
        rec = {
            "name": spec["name"],
            "use_gps_missing_flag": spec["use_gps"],
            "C": spec["C"],
            "class_weight": spec["class_weight"] or "none",
            "sample_weight": spec["sample_weight"],
            "tune_method": "manual",
            **{f"train_{k}": v for k, v in _scores(y_tr, pred_tr, labels).items()},
            **{f"val_{k}": v for k, v in _scores(y_va, pred_va, labels).items()},
        }
        rows.append(rec)
        fitted[spec["name"]] = model

    # GridSearchCV on train only (3-fold), then score the chosen params on val.
    x_tr, y_tr, med_g = _xy(train, True)
    x_va, y_va, _ = _xy(val, True, fill=med_g)
    fills["G_gridsearch_gps_3fold"] = med_g
    grid = GridSearchCV(
        _clf(1.0, "balanced"),
        param_grid={
            "lr__C": [0.1, 1.0, 10.0],
            "lr__class_weight": [None, "balanced"],
        },
        scoring="f1_macro",
        cv=StratifiedKFold(n_splits=3, shuffle=True, random_state=seed),
        n_jobs=1,
        refit=True,
    )
    grid.fit(x_tr, y_tr)
    pred_tr = grid.predict(x_tr)
    pred_va = grid.predict(x_va)
    best_cw = grid.best_params_["lr__class_weight"]
    rows.append(
        {
            "name": "G_gridsearch_gps_3fold",
            "use_gps_missing_flag": True,
            "C": grid.best_params_["lr__C"],
            "class_weight": best_cw or "none",
            "sample_weight": False,
            "tune_method": "GridSearchCV_f1_macro_3fold_train",
            "grid_best_cv_macro_f1": float(grid.best_score_),
            **{f"train_{k}": v for k, v in _scores(y_tr, pred_tr, labels).items()},
            **{f"val_{k}": v for k, v in _scores(y_va, pred_va, labels).items()},
        }
    )
    fitted["G_gridsearch_gps_3fold"] = grid.best_estimator_

    table = pd.DataFrame(rows).sort_values("val_macro_f1", ascending=False)
    winner_name = str(table.iloc[0]["name"])
    winner_row = table.iloc[0].to_dict()
    use_gps = bool(winner_row["use_gps_missing_flag"])
    winner = fitted[winner_name]

    x_te, y_te, _ = _xy(test, use_gps, fill=fills[winner_name])
    pred_te = winner.predict(x_te)
    test_scores = _scores(y_te, pred_te, labels)
    report = classification_report(
        y_te,
        pred_te,
        labels=labels,
        zero_division=0,
        output_dict=True,
    )

    out_dir = artifacts_dir() / "metrics" / "fonseka_logreg"
    out_dir.mkdir(parents=True, exist_ok=True)
    table.to_csv(out_dir / "varieties.csv", index=False)
    pred_path = out_dir / "test_predictions.csv"
    pd.DataFrame({"file_path": test["file_path"], "y_true": y_te.to_numpy(), "y_pred": pred_te}).to_csv(
        pred_path, index=False
    )

    fig, ax = plt.subplots(figsize=(8.2, 6.4))
    ConfusionMatrixDisplay.from_predictions(
        y_te, pred_te, labels=labels, xticks_rotation=35, ax=ax, colorbar=False
    )
    ax.set_title(f"Fonseka Logistic Regression — test ({winner_name})")
    fig.tight_layout()
    fig.savefig(out_dir / "test_confusion_matrix.png", dpi=140)
    plt.close(fig)

    payload = {
        "member": "IT25102546 Fonseka D. V. A. N.",
        "model": "sklearn LogisticRegression + StandardScaler",
        "features_quality": QUALITY_COLS + [OVERLAY_COL],
        "features_gps": GPS_COL,
        "not_used": ["gps_lat", "gps_lon", "width", "height"],
        "validation": "fit train eval_primary; select by val macro-F1; test once",
        "n_train": int(len(train)),
        "n_val": int(len(val)),
        "n_test": int(len(test)),
        "winner": winner_name,
        "winner_val_macro_f1": float(winner_row["val_macro_f1"]),
        "winner_val_accuracy": float(winner_row["val_accuracy"]),
        "test_macro_f1": test_scores["macro_f1"],
        "test_accuracy": test_scores["accuracy"],
        "heuristic_test_macro_f1": 0.2238,
        "test_report": report,
        "varieties_file": str(out_dir / "varieties.csv"),
    }
    (out_dir / "result.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
