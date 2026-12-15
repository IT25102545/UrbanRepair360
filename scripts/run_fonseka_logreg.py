"""
Member 1 Fonseka (IT25102546): Logistic Regression on frozen eval-primary split.

    python scripts/run_fonseka_logreg.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> None:
    from urbanrepair360.models.fonseka_logreg import run_fonseka_logreg

    result = run_fonseka_logreg()
    print(json.dumps({k: v for k, v in result.items() if k != "test_report"}, indent=2))
    print(f"winner: {result['winner']}")
    print(f"val  macro-F1: {result['winner_val_macro_f1']:.4f}")
    print(f"test macro-F1: {result['test_macro_f1']:.4f}  (heuristic was 0.224)")
    print("saved artifacts/metrics/fonseka_logreg/")


if __name__ == "__main__":
    main()
