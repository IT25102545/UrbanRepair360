"""Compare class-only vs learned urgency after people fill the label sheets.

Fits on training labels only. Scores validation only. Does not read test photos.
"""
import csv
import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import cohen_kappa_score

ROOT = Path(r"d:\PROJECTS\AIML NEW")
LABELS = ROOT / "artifacts" / "labels" / "urgency"
IMPACT = ROOT / "artifacts" / "metrics" / "fusion_impact" / "impact_index.csv"
OUT = ROOT / "artifacts" / "metrics" / "fusion_learned"

LABEL_FILES = ("fonseka_urgency_labels.csv", "weerasinghe_urgency_labels.csv")
FEATURES = ("hazard", "damage_area_ratio", "obstruction_ratio", "rel_depth_contrast")


def read_labels(name, split_name):
    path = LABELS / name
    if not path.exists():
        raise SystemExit(f"Missing {path.name}. Put the Colab CSV in artifacts/labels/urgency/.")
    rows = []
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("split") != split_name:
                continue
            raw = str(row.get("human_urgency", "")).strip()
            if raw not in {"1", "2", "3", "4"}:
                raise SystemExit(f"{name} has a bad label on {row.get('group_id')}. Use 1, 2, 3, or 4.")
            rows.append({"group_id": row["group_id"], "y": int(raw)})
    if not rows:
        raise SystemExit(f"{name} has no {split_name} labels.")
    rows.sort(key=lambda item: item["group_id"])
    return rows


def load_features():
    feats = {}
    with IMPACT.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["split"] == "test":
                continue
            feats[row["group_id"]] = {
                "split": row["split"],
                "hazard": float(row["hazard"]),
                "damage_area_ratio": float(row["damage_area_ratio"]),
                "obstruction_ratio": float(row["obstruction_ratio"]),
                "rel_depth_contrast": float(row["rel_depth_contrast"]),
                "urgency": int(row["urgency"]),
            }
    return feats


def matrix(rows, feats, columns):
    x, y, ids = [], [], []
    for row in rows:
        feat = feats[row["group_id"]]
        x.append([feat[col] for col in columns])
        y.append(row["y"])
        ids.append(row["group_id"])
    return np.asarray(x, dtype=float), np.asarray(y, dtype=int), ids


def fit_predict(x_train, y_train, x_val):
    model = LogisticRegression(max_iter=500)
    model.fit(x_train, y_train)
    return model.predict(x_val)


def main():
    feats = load_features()
    train_rows = []
    for name in LABEL_FILES:
        train_rows.extend(read_labels(name, "train"))
    val_sets = {name: read_labels(name, "val") for name in LABEL_FILES}
    ids_a = [r["group_id"] for r in val_sets[LABEL_FILES[0]]]
    ids_b = [r["group_id"] for r in val_sets[LABEL_FILES[1]]]
    if ids_a != ids_b:
        raise SystemExit("The two validation sheets are not the same photos in the same order.")

    y_a = np.array([r["y"] for r in val_sets[LABEL_FILES[0]]])
    y_b = np.array([r["y"] for r in val_sets[LABEL_FILES[1]]])
    agree = float(np.mean(y_a == y_b))
    kappa = float(cohen_kappa_score(y_a, y_b, weights="quadratic"))

    x_train_full, y_train, _ = matrix(train_rows, feats, FEATURES)
    x_val_full, _, _ = matrix(val_sets[LABEL_FILES[0]], feats, FEATURES)
    x_train_cls, _, _ = matrix(train_rows, feats, ("hazard",))
    x_val_cls, _, _ = matrix(val_sets[LABEL_FILES[0]], feats, ("hazard",))

    pred_cls = fit_predict(x_train_cls, y_train, x_val_cls)
    pred_full = fit_predict(x_train_full, y_train, x_val_full)
    formula = np.array([feats[group_id]["urgency"] for group_id in ids_a], dtype=int)

    def qwk(pred, target):
        return float(cohen_kappa_score(target, pred, weights="quadratic"))

    summary = {
        "n_train_labels": int(len(train_rows)),
        "n_val": int(len(y_a)),
        "val_exact_agreement": agree,
        "val_quadratic_weighted_kappa_between_labelers": kappa,
        "class_only_qwk_vs_fonseka": qwk(pred_cls, y_a),
        "class_only_qwk_vs_weerasinghe": qwk(pred_cls, y_b),
        "learned_head_qwk_vs_fonseka": qwk(pred_full, y_a),
        "learned_head_qwk_vs_weerasinghe": qwk(pred_full, y_b),
        "formula_qwk_vs_fonseka": qwk(formula, y_a),
        "formula_qwk_vs_weerasinghe": qwk(formula, y_b),
        "features_class_only": ["hazard"],
        "features_learned_head": list(FEATURES),
        "test_photos": "not used",
        "note": "Both learned models were fit on the training labels only. Formula urgency was scored against the validation labels and was not used as a training label. Test photos were not labelled.",
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "val_comparison.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
