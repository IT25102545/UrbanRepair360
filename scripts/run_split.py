"""
Grouped 65/15/10/10 split on CLEAN images only (after preprocess).

    python scripts/run_split.py
    python scripts/run_split.py --force   # rebuild from keepers; drops extra train augs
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
        help="Rebuild the official split even if it already exists (unfreezes test groups).",
    )
    args = parser.parse_args()
    from urbanrepair360.data.rebuild_clean import rebuild_clean_split_and_eda

    rebuild_clean_split_and_eda(force=args.force)


if __name__ == "__main__":
    main()
