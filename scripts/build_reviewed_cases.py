"""Write one case record for every reviewed SAM2 mask.

    python scripts/build_reviewed_cases.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from urbanrepair360.inference.cases import write_reviewed_cases  # noqa: E402


def main() -> None:
    path = write_reviewed_cases()
    count = sum(1 for _ in path.open(encoding="utf-8")) - 1
    print(f"Wrote {count} cases to {path}")


if __name__ == "__main__":
    main()
