"""Optional score mix. The Colab notebooks now train the value pass instead.

Do not use this script for the ConvNeXt -> DINOv2 -> SigLIP -> ViT chain.

Reads artifacts/cases/class_probs_1.csv, dinov2_scores.csv, siglip_scores.csv,
and vit_scores.csv. Writes class_probs_2.csv, class_probs_3.csv, and final_class.csv.

    python scripts/mix_class_probs.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CASE_DIR = ROOT / "artifacts" / "cases"
CLASSES = [
    "littering_garbage",
    "vandalism",
    "broken_road_sign",
    "damaged_road",
    "illegal_parking",
    "mixed_issues",
    "pothole",
]


def mix(previous: pd.DataFrame, current: pd.DataFrame) -> pd.DataFrame:
    left = previous.set_index("group_id")[CLASSES]
    right = current.set_index("group_id")[CLASSES]
    both = left.add(right.loc[left.index], fill_value=0) * 0.5
    totals = both.sum(axis=1).replace(0, 1)
    mixed = both.div(totals, axis=0)
    mixed.insert(0, "group_id", mixed.index)
    return mixed.reset_index(drop=True)


def main() -> None:
    needed = [
        "class_probs_1.csv",
        "dinov2_scores.csv",
        "siglip_scores.csv",
        "vit_scores.csv",
    ]
    missing = [name for name in needed if not (CASE_DIR / name).exists()]
    if missing:
        sys.exit("Missing Colab exports: " + ", ".join(missing))

    probs_1 = pd.read_csv(CASE_DIR / "class_probs_1.csv")
    dinov2 = pd.read_csv(CASE_DIR / "dinov2_scores.csv")
    siglip = pd.read_csv(CASE_DIR / "siglip_scores.csv")
    vit = pd.read_csv(CASE_DIR / "vit_scores.csv")

    probs_2 = mix(probs_1, dinov2)
    probs_3 = mix(probs_2, siglip)
    probs_2.to_csv(CASE_DIR / "class_probs_2.csv", index=False)
    probs_3.to_csv(CASE_DIR / "class_probs_3.csv", index=False)

    vit_indexed = vit.set_index("group_id")[CLASSES]
    final = pd.DataFrame({
        "group_id": vit_indexed.index,
        "final_class": vit_indexed.idxmax(axis=1).values,
        "class_confidence": vit_indexed.max(axis=1).values,
    })
    final.to_csv(CASE_DIR / "final_class.csv", index=False)
    print(f"Wrote {len(final)} rows to {CASE_DIR}")


if __name__ == "__main__":
    main()
