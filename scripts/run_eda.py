"""
EDA figures + review gallery on the official CLEAN split.

    python scripts/run_eda.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> None:
    import pandas as pd
    from urbanrepair360.config import artifacts_dir
    from urbanrepair360.eda.analyze import run_eda
    from urbanrepair360.tables import normalize_index

    path = artifacts_dir() / "splits" / "split_manifest.csv"
    if not path.exists():
        raise FileNotFoundError("Run python scripts/run_split.py first (clean split).")
    df = normalize_index(pd.read_csv(path))
    if "eval_primary" in df.columns:
        df = df.loc[df["eval_primary"]].copy()
    paths = run_eda(df)
    print("clean images", len(df))
    print("wrote", len(paths), "figures under reports/eda/figures/")


if __name__ == "__main__":
    main()
