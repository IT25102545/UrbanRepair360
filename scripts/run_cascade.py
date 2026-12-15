"""Run one image through the Final-document cascade.

Examples:
    python scripts/run_cascade.py --group g01269
    python scripts/run_cascade.py --image data_processed/train/littering_garbage/g01269.jpg
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from urbanrepair360.inference.cascade import run_case  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", default=None)
    parser.add_argument("--group", default=None)
    parser.add_argument("--class-slug", default=None)
    parser.add_argument("--lat", type=float, default=None)
    parser.add_argument("--lon", type=float, default=None)
    args = parser.parse_args()
    if not args.image and not args.group:
        parser.error("Pass --image or --group")

    packet = run_case(
        args.image,
        group_id=args.group,
        class_slug=args.class_slug,
        lat=args.lat,
        lon=args.lon,
    )
    summary = {
        "group_id": packet["group_id"],
        "final_class": packet["final_class"],
        "approved_mask": packet["approved_mask"],
        "mask_review_status": packet["mask_review_status"],
        "area": packet["area"],
        "obstruction": packet["obstruction"],
        "depth_contrast": packet["depth_contrast"],
        "urgency": packet["urgency"],
        "needs_person": packet["needs_person"],
        "dashboard_ready": packet["dashboard_ready"],
        "stages": [row["stage"] + ": " + row["status"] for row in packet["stages"]],
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
