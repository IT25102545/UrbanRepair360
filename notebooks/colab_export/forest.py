"""IT25102547 Weerasinghe — Decision Tree / Random Forest on the same frozen tabular features as Fonseka.

Trees fit quality + GPS-missing flag. No gps_lat/lon, no width/height.
Select by val macro-F1; test the winner once.
"""
from __future__ import annotations

import json

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import ConfusionMatrixDisplay, classification_report
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.tree import DecisionTreeClassifier

from urbanrepair360.config import artifacts_dir, load_config, official_split_path
from urbanrepair360.models.fonseka_logreg import (
    GPS_COL,
    OVERLAY_COL,
    QUALITY_COLS,
    _prepare,
    _scores,
    _split_mask,
    _xy,
)

VARIETIES = [
    {"name": "A_dt_depth3", "kind": "dt", "max_depth": 3, "class_weight": None, "min_samples_leaf": 1, "n_estimators": None},
    {"name": "B_dt_depth6", "kind": "dt", "max_depth": 6, "class_weight": None, "min_samples_leaf": 1, "n_estimators": None},
    {"name": "C_dt_unlimited", "kind": "dt", "max_depth": None, "class_weight": None, "min_samples_leaf": 1, "n_estimators": None},
    {"name": "D_dt_depth6_balanced", "kind": "dt", "max_depth": 6, "class_weight": "balanced", "min_samples_leaf": 1, "n_estimators": None},
    {"name": "E_dt_depth6_leaf10", "kind": "dt", "max_depth": 6, "class_weight": None, "min_samples_leaf": 10, "n_estimators": None},
    {"name": "F_rf_100_depth8_balanced", "kind": "rf", "max_depth": 8, "class_weight": "balanced", "min_samples_leaf": 1, "n_estimators": 100},
    {"name": "G_rf_200_unlimited", "kind": "rf", "max_depth": None, "class_weight": None, "min_samples_leaf": 1, "n_estimators": 200},
]


def _make(spec: dict, seed: int):
    cw = spec["class_weight"]
    depth = spec["max_depth"]
    leaf = spec["min_samples_leaf"]
    if spec["kind"] == "dt":
        return DecisionTreeClassifier(
            max_depth=depth,
            class_weight=cw,
            min_samples_leaf=leaf,
            random_state=seed,
        )
    return RandomForestClassifier(
        n_estimators=int(spec["n_estimators"]),
        max_depth=depth,
        class_weight=cw,
        min_samples_leaf=leaf,
        random_state=seed,
        n_jobs=1,
    )


def run_weerasinghe_forest() -> dict:
    print("Weerasinghe forest: loading frozen split...", flush=True)
    cfg = load_config()
    seed = int(cfg["project"]["seed"])
    labels = [c["slug"] for c in cfg["classes"]]
    df = _prepare(pd.read_csv(official_split_path()))
    train = df.loc[_split_mask(df, "train")].copy()
    val = df.loc[_split_mask(df, "val")].copy()
    test = df.loc[_split_mask(df, "test")].copy()
    if train.empty or val.empty or test.empty:
        raise RuntimeError("Frozen split is missing train/val/test eval_primary rows.")

    x_tr, y_tr, med = _xy(train, True)
    x_va, y_va, _ = _xy(val, True, fill=med)
    x_te, y_te, _ = _xy(test, True, fill=med)

    rows = []
    fitted = {}
    for spec in VARIETIES:
        model = _make(spec, seed)
        model.fit(x_tr, y_tr)
        rec = {
            "name": spec["name"],
            "kind": spec["kind"],
            "max_depth": spec["max_depth"] if spec["max_depth"] is not None else "none",
            "class_weight": spec["class_weight"] or "none",
            "min_samples_leaf": spec["min_samples_leaf"],
            "n_estimators": spec["n_estimators"] if spec["n_estimators"] is not None else "",
            "tune_method": "manual",
            "use_gps_missing_flag": True,
            **{f"train_{k}": v for k, v in _scores(y_tr, model.predict(x_tr), labels).items()},
            **{f"val_{k}": v for k, v in _scores(y_va, model.predict(x_va), labels).items()},
        }
        rows.append(rec)
        fitted[spec["name"]] = model

    grid = GridSearchCV(
        RandomForestClassifier(random_state=seed, n_jobs=1),
        param_grid={
            "n_estimators": [100],
            "max_depth": [6, 8, None],
            "class_weight": [None, "balanced"],
            "min_samples_leaf": [1, 5],
        },
        scoring="f1_macro",
        cv=StratifiedKFold(n_splits=3, shuffle=True, random_state=seed),
        n_jobs=1,
        refit=True,
    )
    grid.fit(x_tr, y_tr)
    bp = grid.best_params_
    rows.append(
        {
            "name": "H_gridsearch_rf_3fold",
            "kind": "rf",
            "max_depth": bp["max_depth"] if bp["max_depth"] is not None else "none",
            "class_weight": bp["class_weight"] or "none",
            "min_samples_leaf": bp["min_samples_leaf"],
            "n_estimators": bp["n_estimators"],
            "tune_method": "GridSearchCV_f1_macro_3fold_train",
            "use_gps_missing_flag": True,
            "grid_best_cv_macro_f1": float(grid.best_score_),
            **{f"train_{k}": v for k, v in _scores(y_tr, grid.predict(x_tr), labels).items()},
            **{f"val_{k}": v for k, v in _scores(y_va, grid.predict(x_va), labels).items()},
        }
    )
    fitted["H_gridsearch_rf_3fold"] = grid.best_estimator_

    table = pd.DataFrame(rows).sort_values("val_macro_f1", ascending=False)
    winner_name = str(table.iloc[0]["name"])
    winner_row = table.iloc[0].to_dict()
    winner = fitted[winner_name]
    pred_te = winner.predict(x_te)
    test_scores = _scores(y_te, pred_te, labels)
    report = classification_report(y_te, pred_te, labels=labels, zero_division=0, output_dict=True)

    out_dir = artifacts_dir() / "metrics" / "weerasinghe_forest"
    out_dir.mkdir(parents=True, exist_ok=True)
    table.to_csv(out_dir / "varieties.csv", index=False)
    pd.DataFrame({"file_path": test["file_path"], "y_true": y_te.to_numpy(), "y_pred": pred_te}).to_csv(
        out_dir / "test_predictions.csv", index=False
    )

    fig, ax = plt.subplots(figsize=(8.2, 6.4))
    ConfusionMatrixDisplay.from_predictions(
        y_te, pred_te, labels=labels, xticks_rotation=35, ax=ax, colorbar=False
    )
    ax.set_title(f"Weerasinghe tree/forest — test ({winner_name})")
    fig.tight_layout()
    fig.savefig(out_dir / "test_confusion_matrix.png", dpi=140)
    plt.close(fig)

    importances = getattr(winner, "feature_importances_", None)
    if importances is not None:
        feats = list(x_tr.columns)
        order = importances.argsort()
        fig, ax = plt.subplots(figsize=(7.2, 4.2))
        ax.barh([feats[i] for i in order], importances[order], color="#3b6d9a")
        ax.set_xlabel("Gini importance (train)")
        ax.set_title("Weerasinghe winner — feature importance")
        fig.tight_layout()
        fig.savefig(out_dir / "feature_importance.png", dpi=140)
        plt.close(fig)

    payload = {
        "member": "IT25102547 Weerasinghe R. A.",
        "model": "sklearn DecisionTreeClassifier / RandomForestClassifier",
        "features_quality": QUALITY_COLS + [OVERLAY_COL, GPS_COL],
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
        "fonseka_test_macro_f1": 0.3728,
        "heuristic_test_macro_f1": 0.2238,
        "test_report": report,
        "grid_best_params": {k: (v if v is not None else "none") for k, v in bp.items()},
        "varieties_file": str(out_dir / "varieties.csv"),
    }
    (out_dir / "result.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
