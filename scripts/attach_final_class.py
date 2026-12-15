"""Add the ViT value-pass class onto the 484 reviewed cases.

    python scripts/attach_final_class.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CASE_DIR = ROOT / "artifacts" / "cases"


def main() -> None:
    final_path = CASE_DIR / "final_class.csv"
    reviewed_path = CASE_DIR / "reviewed_cases.csv"
    if not final_path.exists():
        sys.exit("Missing artifacts/cases/final_class.csv. Download it from Drive first.")

    reviewed = pd.read_csv(reviewed_path)
    final = pd.read_csv(final_path)[["group_id", "final_class", "class_confidence"]]
    passed = reviewed.merge(final, on="group_id", how="left")
    missing = int(passed["final_class"].isna().sum())
    if missing:
        sys.exit(f"{missing} reviewed cases have no final_class. Check the downloaded file.")

    changed = int((passed["final_class"] != passed["class_slug"]).sum())
    destination = CASE_DIR / "passed_cases.csv"
    passed.to_csv(destination, index=False)
    print(f"Wrote {len(passed)} cases to {destination}")
    print(f"Class changed from the folder label in {changed} cases")


if __name__ == "__main__":
    main()
