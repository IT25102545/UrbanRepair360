from pathlib import Path
import pandas as pd

root = Path(r"d:\PROJECTS\AIML NEW")
out = root / "artifacts" / "masks" / "assignments"
out.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(root / "artifacts/splits/split_manifest.csv")
for c in ("eval_primary", "usable"):
    df[c] = df[c].astype(str).str.lower().isin(["true", "1", "yes"])

pool = df[df["eval_primary"] & df["usable"]].copy()
# Prefer unique group_id (one image per group)
pool = pool.drop_duplicates("group_id", keep="first")

# Target 1200: take all rare classes, then sample the rest stratified-ish
rare = ["illegal_parking", "mixed_issues", "damaged_road"]
keep_parts = []
for slug, sub in pool.groupby("class_slug", sort=True):
    sub = sub.sample(frac=1, random_state=42)
    if slug in rare:
        keep_parts.append(sub)  # take all
    else:
        keep_parts.append(sub)

shuffled = pd.concat(keep_parts, ignore_index=True)
# Put rare first so they are not dropped, then fill to 1200 with round-robin from remaining
rare_rows = shuffled[shuffled["class_slug"].isin(rare)]
common = shuffled[~shuffled["class_slug"].isin(rare)].sample(frac=1, random_state=42)
need = 1200 - len(rare_rows)
picked = pd.concat([rare_rows, common.head(max(0, need))], ignore_index=True)
picked = picked.sample(frac=1, random_state=42).reset_index(drop=True)
picked["mask_id"] = [f"m{i:04d}" for i in range(len(picked))]

members = ["fonseka", "weerasinghe", "wimalasiri", "herath", "samarakoon"]
picked["assignee"] = [members[i % 5] for i in range(len(picked))]

cols = [
    "mask_id",
    "assignee",
    "split",
    "class_slug",
    "group_id",
    "processed_path",
    "eval_primary",
]
picked[cols].to_csv(out / "all_1200.csv", index=False)
for name in members:
    sub = picked[picked["assignee"] == name][cols]
    sub.to_csv(out / f"{name}.csv", index=False)
    print(name, len(sub), dict(sub["class_slug"].value_counts()))

print("total", len(picked))
print(picked["split"].value_counts().to_string())
