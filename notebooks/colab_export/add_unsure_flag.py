import pandas as pd
from pathlib import Path

path = Path(r"d:\PROJECTS\AIML NEW\artifacts\cases\passed_cases.csv")
df = pd.read_csv(path)
df["unsure_flag"] = df["class_confidence"].astype(float) < 0.5
df.to_csv(path, index=False)
Path(r"d:\PROJECTS\AIML NEW\reports\_unsure.txt").write_text(
    f"rows {len(df)}\nunsure {int(df.unsure_flag.sum())}\nsure {int((~df.unsure_flag).sum())}\n",
    encoding="utf-8",
)
