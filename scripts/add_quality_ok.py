import pandas as pd
from pathlib import Path

root = Path(r"d:\PROJECTS\AIML NEW")
cases = pd.read_csv(root / "artifacts/cases/passed_cases.csv")
manifest = pd.read_csv(root / "artifacts/splits/split_manifest.csv")
for col in ("usable", "readable"):
    manifest[col] = manifest[col].astype(str).str.lower().isin(["true", "1", "yes"])
keep = manifest[["group_id", "readable", "usable", "quality_tier"]].drop_duplicates("group_id")
drop = [c for c in ("readable", "usable", "quality_tier", "quality_ok") if c in cases.columns]
out = cases.drop(columns=drop).merge(keep, on="group_id", how="left")
missing = int(out["readable"].isna().sum())
out["quality_ok"] = (
    out["readable"].fillna(False)
    & out["usable"].fillna(False)
    & (out["quality_tier"] != "unreadable")
)
out.to_csv(root / "artifacts/cases/passed_cases.csv", index=False)
(root / "reports/_quality_ok.txt").write_text(
    f"rows {len(out)}\nmissing {missing}\ntrue {int(out.quality_ok.sum())}\nfalse {int((~out.quality_ok).sum())}\n{out.quality_tier.value_counts().to_string()}\n",
    encoding="utf-8",
)
