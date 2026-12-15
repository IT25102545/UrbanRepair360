import pandas as pd
from pathlib import Path

root = Path(r"d:\PROJECTS\AIML NEW\artifacts\splits")
out = Path(r"d:\PROJECTS\AIML NEW\reports\_split_counts.txt")
lines = []
for name in ["split_manifest.csv", "split_manifest_eval_primary.csv", "train_extra_augs.csv"]:
    p = root / name
    df = pd.read_csv(p, low_memory=False)
    lines.append(f"== {name} rows={len(df)}")
    if "eval_primary" in df.columns:
        lines.append("eval_primary=" + str(df["eval_primary"].value_counts(dropna=False).to_dict()))
        if df["eval_primary"].dtype == bool:
            mask = df["eval_primary"] == True
        else:
            mask = df["eval_primary"].astype(str).str.lower().isin(["true", "1", "yes"])
        prim = df[mask]
        lines.append(f"primary_total={len(prim)}")
        if "split" in df.columns:
            lines.append("primary_split=" + str(prim["split"].value_counts().to_dict()))
            lines.append("all_split=" + str(df["split"].value_counts().to_dict()))
    elif "split" in df.columns:
        lines.append("split=" + str(df["split"].value_counts().to_dict()))
    lines.append("")
out.write_text("\n".join(lines), encoding="utf-8")
print("wrote", out)
