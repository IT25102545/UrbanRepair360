"""
Advance the locked clean data pipeline (letterbox, train-only extra augs,
residual near-dups, label-noise weights). Does not move test groups.

    python scripts/run_advance_data.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> None:
    from urbanrepair360.data.advance import run_advance_data

    run_advance_data()


if __name__ == "__main__":
    main()
