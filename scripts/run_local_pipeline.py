"""
Full local CPU pipeline: audit → group → (if preprocess exists) clean split → EDA → heuristic.

    python scripts/run_local_pipeline.py
    python scripts/run_local_pipeline.py --skip-audit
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
        "--skip-audit",
        action="store_true",
        help="Reuse artifacts/audit/image_index.* (skip re-hashing 9660 files).",
    )
    args = parser.parse_args()
    from urbanrepair360.pipeline import run_local_pipeline

    run_local_pipeline(skip_audit=args.skip_audit)


if __name__ == "__main__":
    from multiprocessing import freeze_support

    freeze_support()
    main()
