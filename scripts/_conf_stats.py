import pandas as pd
from pathlib import Path

df = pd.read_csv(Path(r"d:\PROJECTS\AIML NEW\artifacts\cases\passed_cases.csv"))
c = df["class_confidence"].astype(float)
lines = [
    f"n {len(df)}",
    f"min {c.min():.6f}",
    f"p05 {c.quantile(0.05):.6f}",
    f"median {c.median():.6f}",
    f"below_0.5 {(c < 0.5).sum()}",
    f"below_0.7 {(c < 0.7).sum()}",
    f"below_0.9 {(c < 0.9).sum()}",
]
Path(r"d:\PROJECTS\AIML NEW\reports\_conf.txt").write_text("\n".join(lines), encoding="utf-8")
