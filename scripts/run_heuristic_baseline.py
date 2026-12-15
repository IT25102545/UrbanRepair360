"""
Non-ML filename/pixel heuristic on the official test split (eval_primary).

    python scripts/run_heuristic_baseline.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> None:
    import pandas as pd
    from urbanrepair360.config import artifacts_dir
    from urbanrepair360.models.heuristic import run_heuristic_baseline

    path = artifacts_dir() / "splits" / "split_manifest.csv"
    if not path.exists():
        raise FileNotFoundError("Run scripts/run_split.py first.")
    df = pd.read_csv(path)
    metrics = run_heuristic_baseline(df)
    print(f"macro-F1: {metrics['macro_f1']:.4f}  n={metrics['n_test_eval_primary']}")
    print("saved artifacts/metrics/heuristic_baseline.json")


if __name__ == "__main__":
    main()
