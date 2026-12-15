import pandas as pd
from pathlib import Path

root = Path(r"d:\PROJECTS\AIML NEW")
path = root / "artifacts/cases/passed_cases.csv"
df = pd.read_csv(path)


def as_bool(series: pd.Series) -> pd.Series:
    return series.astype(str).str.lower().isin(["true", "1", "yes"])


illegal = df["final_class"].eq("illegal_parking")
unsure = as_bool(df["unsure_flag"])
quality_fail = ~as_bool(df["quality_ok"])
urgency4 = df["urgency"].astype(int).eq(4)

df["needs_person"] = illegal | unsure | quality_fail | urgency4
df["auto_fine"] = False
df.to_csv(path, index=False)

lines = [
    f"rows {len(df)}",
    f"needs_person {int(df['needs_person'].sum())}",
    f"continue {int((~df['needs_person']).sum())}",
    f"illegal_parking {int(illegal.sum())}",
    f"unsure_flag {int(unsure.sum())}",
    f"quality_fail {int(quality_fail.sum())}",
    f"urgency_4 {int(urgency4.sum())}",
    f"auto_fine_true {int(df['auto_fine'].sum())}",
    "",
    "example_needs_person",
]
show = df.loc[df["needs_person"], ["group_id", "final_class", "class_confidence", "unsure_flag", "quality_ok", "urgency", "needs_person", "auto_fine"]].head(1)
clear = df.loc[~df["needs_person"], ["group_id", "final_class", "class_confidence", "unsure_flag", "quality_ok", "urgency", "needs_person", "auto_fine"]].head(1)
lines.append(show.to_csv(index=False).strip())
lines.append("")
lines.append("example_continue")
lines.append(clear.to_csv(index=False).strip())
(root / "reports/_needs_person.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
