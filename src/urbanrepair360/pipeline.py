from __future__ import annotations

import pandas as pd

from urbanrepair360.config import artifacts_dir, decisions_path, official_split_path
from urbanrepair360.data.audit import run_audit
from urbanrepair360.data.grouping import assign_groups, persist_index
from urbanrepair360.tables import normalize_index


def load_image_index() -> pd.DataFrame:
    csv = artifacts_dir() / "audit" / "image_index.csv"
    if not csv.exists():
        raise FileNotFoundError("Run scripts/run_audit.py first (missing image_index).")
    return normalize_index(pd.read_csv(csv))


def run_local_pipeline(*, skip_audit: bool = False) -> None:
    if skip_audit:
        df = load_image_index()
        if "group_id" not in df.columns:
            df = assign_groups(df)
            persist_index(df)
    else:
        df = run_audit()
        df = assign_groups(df)
        persist_index(df)

    manifest = official_split_path()
    if manifest.exists():
        n = sum(1 for _ in manifest.open(encoding="utf-8")) - 1
        print(f"Official split is frozen ({n} rows): {manifest}")
        print("Do not resplit. Train on Colab T4 with eval_primary + train_sample_weight.")
        return
    if decisions_path().exists():
        print("Keep/drop log exists. Next: python scripts/run_split.py")
        return
    print("Audit saved. Next: python scripts/run_preprocess.py")
