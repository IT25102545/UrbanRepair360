"""Build one case for every human-reviewed SAM2 mask.

Uses the saved geometry and urgency tables. Does not retrain models and does
not review the masks again.
"""

from __future__ import annotations

import csv
from pathlib import Path

from urbanrepair360.config import artifacts_dir, load_config, project_root
from urbanrepair360.data.gps import parse_gps_from_name

CASE_FIELDS = (
    "group_id",
    "split",
    "class_slug",
    "image_path",
    "lat",
    "lon",
    "approved_mask",
    "area",
    "obstruction",
    "depth_contrast",
    "hazard",
    "impact",
    "urgency",
    "needs_person",
    "auto_fine",
)


def _read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _image_index() -> dict[str, Path]:
    root = project_root() / load_config()["paths"]["processed_dir"]
    return {path.stem: path for path in root.glob("**/*.jpg")}


def build_reviewed_cases() -> list[dict[str, str]]:
    mask_dir = artifacts_dir() / "masks" / "png"
    impact_path = artifacts_dir() / "metrics" / "fusion_impact" / "impact_index.csv"
    images = _image_index()
    cases: list[dict[str, str]] = []

    for row in _read_rows(impact_path):
        group_id = row["group_id"]
        mask_path = mask_dir / f"{group_id}.png"
        if not mask_path.exists():
            raise FileNotFoundError(f"Missing approved mask for {group_id}")
        image_path = images.get(group_id)
        lat, lon = parse_gps_from_name(image_path.name) if image_path else (None, None)
        urgency = int(float(row["urgency"]))
        needs_person = row["class_slug"] == "illegal_parking" or urgency == 4
        cases.append(
            {
                "group_id": group_id,
                "split": row["split"],
                "class_slug": row["class_slug"],
                "image_path": str(image_path) if image_path else "",
                "lat": "" if lat is None else str(lat),
                "lon": "" if lon is None else str(lon),
                "approved_mask": str(mask_path),
                "area": row["damage_area_ratio"],
                "obstruction": row["obstruction_ratio"],
                "depth_contrast": row["rel_depth_contrast"],
                "hazard": row["hazard"],
                "impact": row["impact_index"],
                "urgency": str(urgency),
                "needs_person": str(needs_person),
                "auto_fine": "False",
            }
        )
    return cases


def write_reviewed_cases(path: Path | None = None) -> Path:
    destination = path or (artifacts_dir() / "cases" / "reviewed_cases.csv")
    destination.parent.mkdir(parents=True, exist_ok=True)
    cases = build_reviewed_cases()
    with destination.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CASE_FIELDS)
        writer.writeheader()
        writer.writerows(cases)
    return destination
