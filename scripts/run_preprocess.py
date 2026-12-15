"""
Remove blank/destroyed frames, keep one image per visual group, letterbox 384.

Does not delete files in data/. Writes artifacts/preprocess/image_decisions.csv.

    python scripts/run_preprocess.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--force",
        action="store_true",
        help="Rebuild keepers even if the official split is frozen.",
    )
    args = parser.parse_args()
    from urbanrepair360.data.preprocess import run_preprocess

    run_preprocess(force=args.force)


if __name__ == "__main__":
    main()
