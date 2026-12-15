"""Grow the mask set from 1200 to 1500. Samarakoon stays at 0 jobs."""
from pathlib import Path
import pandas as pd
import runpy

ROOT = Path(__file__).resolve().parents[1]
ASSIGN = ROOT / "artifacts/masks/assignments"
others = ["fonseka", "weerasinghe", "wimalasiri", "herath"]
TARGET = 1500

cur = pd.read_csv(ASSIGN / "all_1200.csv")
have = set(cur["group_id"].astype(str))

man = pd.read_csv(ROOT / "artifacts/splits/split_manifest.csv")
for c in ("eval_primary", "usable"):
    man[c] = man[c].astype(str).str.lower().isin(["true", "1", "yes"])
pool = man[man["eval_primary"] & man["usable"]].drop_duplicates("group_id")
pool = pool[~pool["group_id"].astype(str).isin(have)]

need = TARGET - len(cur)
rare = ["illegal_parking", "mixed_issues", "damaged_road"]
extra_rare = pool[pool["class_slug"].isin(rare)]
extra_common = pool[~pool["class_slug"].isin(rare)].sample(frac=1, random_state=7)
extra = pd.concat([extra_rare, extra_common], ignore_index=True).head(need)

start = 1200
rows = []
for i, (_, row) in enumerate(extra.iterrows()):
    rows.append(
        {
            "mask_id": f"m{start + i:04d}",
            "assignee": others[i % 4],
            "split": row.split,
            "class_slug": row.class_slug,
            "group_id": row.group_id,
            "processed_path": row.processed_path,
            "eval_primary": True,
        }
    )
add = pd.DataFrame(rows)
full = pd.concat([cur, add], ignore_index=True)
assert full["group_id"].nunique() == len(full)
full.to_csv(ASSIGN / "all_1500.csv", index=False)
full.to_csv(ASSIGN / "all_1200.csv", index=False)

for name in others:
    sub = full[full["assignee"] == name]
    sub.to_csv(ASSIGN / f"{name}.csv", index=False)
    print(name, len(sub), dict(sub["class_slug"].value_counts()))

pd.DataFrame(columns=full.columns).to_csv(ASSIGN / "samarakoon.csv", index=False)
print("total", len(full), "samarakoon", 0)

runpy.run_path(str(ROOT / "scripts/pack_mask_assignments.py"), run_name="__main__")
