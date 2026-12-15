from __future__ import annotations

import pandas as pd

BOOL_COLS = (
    "readable",
    "gps_in_filename",
    "label_conflict",
    "has_detector_overlay",
    "is_exact_duplicate",
    "is_canonical_hash",
    "eval_primary",
    "usable",
    "has_roboflow_export",
    "is_extra_aug",
    "letterboxed",
    "residual_leak",
    "keep_processed",
)


def coerce_bool(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series
    return series.astype(str).str.lower().isin(["1", "true", "yes"])


def normalize_index(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in BOOL_COLS:
        if col in out.columns:
            out[col] = coerce_bool(out[col])
    return out
