"""
Member 2 Weerasinghe (IT25102547): Decision Tree / Random Forest on frozen eval-primary split.

    python scripts/run_weerasinghe_forest.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> None:
    from urbanrepair360.models.weerasinghe_forest import run_weerasinghe_forest

    result = run_weerasinghe_forest()
    print(json.dumps({k: v for k, v in result.items() if k != "test_report"}, indent=2))
    print(f"winner: {result['winner']}")
    print(f"val  macro-F1: {result['winner_val_macro_f1']:.4f}")
    print(f"test macro-F1: {result['test_macro_f1']:.4f}")
    print("saved artifacts/metrics/weerasinghe_forest/")


if __name__ == "__main__":
    main()
