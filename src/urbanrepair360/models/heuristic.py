from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
from sklearn.metrics import classification_report, f1_score

from urbanrepair360.config import artifacts_dir, load_config
from urbanrepair360.tables import normalize_index

_GPS = re.compile(r"(?<!\d)(\d{1,2})-(\d+)--(\d{1,3})-(\d+)(?!\d)")
_KEYWORDS: list[tuple[str, re.Pattern[str]]] = [
    ("illegal_parking", re.compile(r"park|occupied|khaleej|car-park|badpark", re.I)),
    ("vandalism", re.compile(r"vandal|graffiti|banksy|spray", re.I)),
    ("broken_road_sign", re.compile(r"sign|billboard|roadsign", re.I)),
    ("pothole", re.compile(r"pothole|pot-hole|pot_hole", re.I)),
    ("damaged_road", re.compile(r"crack|damage|asphalt|hump", re.I)),
    ("littering_garbage", re.compile(r"litter|garbage|trash|waste|dump", re.I)),
    ("mixed_issues", re.compile(r"mixed", re.I)),
]


def predict_row(rec: pd.Series) -> str:
    name = str(rec.get("filename") or Path(str(rec["file_path"])).name)
    if rec.get("gps_in_filename") or _GPS.search(name):
        return "littering_garbage"
    if rec.get("has_detector_overlay"):
        return "illegal_parking"
    for slug, pattern in _KEYWORDS:
        if pattern.search(name):
            return slug
    return "pothole"  # majority-class prior


def run_heuristic_baseline(df: pd.DataFrame) -> dict:
    df = normalize_index(df)
    cfg = load_config()
    test = df[(df["split"] == "test") & (df["eval_primary"]) & (df["readable"])].copy()
    if test.empty:
        test = df[(df["split"] == "test") & (df["readable"])].copy()
    test["filename"] = test["file_path"].map(lambda p: Path(p).name)
    test["y_true"] = test["class_slug"]
    test["y_pred"] = test.apply(predict_row, axis=1)
    labels = [c["slug"] for c in cfg["classes"]]
    macro = float(f1_score(test["y_true"], test["y_pred"], labels=labels, average="macro", zero_division=0))
    report = classification_report(
        test["y_true"],
        test["y_pred"],
        labels=labels,
        zero_division=0,
        output_dict=True,
    )
    payload = {
        "primary_metric": "macro_f1",
        "macro_f1": macro,
        "n_test_eval_primary": int(len(test)),
        "note": "Non-ML control on the CLEAN test split. Filename GPS, overlay colours, keywords, else majority class pothole. Folder labels are not used as features.",
        "report": report,
    }
    out_dir = artifacts_dir() / "metrics"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "heuristic_baseline.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    pred_path = out_dir / "heuristic_baseline_test_predictions.csv"
    test[["file_path", "y_true", "y_pred"]].to_csv(pred_path, index=False)
    return payload
