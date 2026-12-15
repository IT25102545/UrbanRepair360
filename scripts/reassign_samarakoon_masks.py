"""Move Samarakoon's mask jobs onto the other four members, then rebuild zips."""
from pathlib import Path
import pandas as pd
import runpy

ROOT = Path(__file__).resolve().parents[1]
ASSIGN = ROOT / "artifacts/masks/assignments"
others = ["fonseka", "weerasinghe", "wimalasiri", "herath"]

all_path = ASSIGN / "all_1200.csv"
all_df = pd.read_csv(all_path)
mine = all_df[all_df["assignee"] == "samarakoon"].copy().reset_index(drop=True)
keep = all_df[all_df["assignee"] != "samarakoon"].copy()
mine["assignee"] = [others[i % 4] for i in range(len(mine))]
new_all = pd.concat([keep, mine], ignore_index=True)
new_all.to_csv(all_path, index=False)

cols = list(new_all.columns)
for name in others:
    sub = new_all[new_all["assignee"] == name]
    sub.to_csv(ASSIGN / f"{name}.csv", index=False)
    print(name, len(sub))

# Samarakoon no longer masks
empty = new_all.iloc[0:0]
empty.to_csv(ASSIGN / "samarakoon.csv", index=False)
print("samarakoon", 0, "moved", len(mine))

runpy.run_path(str(ROOT / "scripts/pack_mask_assignments.py"), run_name="__main__")
