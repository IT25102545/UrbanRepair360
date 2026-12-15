"""
Audit every JPEG: SHA-256, dHash, GPS, quality, then group near-duplicates.

Usage (this PC):
    python scripts/run_audit.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    from urbanrepair360.data.audit import run_audit
    from urbanrepair360.data.grouping import assign_groups, persist_index

    df = run_audit(workers=args.workers)
    df = assign_groups(df)
    persist_index(df)
    print(f"audited {len(df)} files → artifacts/audit/image_index.csv")
    print(f"groups: {df['group_id'].nunique()}  unreadable: {(~df['readable']).sum()}")


if __name__ == "__main__":
    from multiprocessing import freeze_support

    freeze_support()
    main()
