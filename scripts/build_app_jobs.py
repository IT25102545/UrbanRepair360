"""Put the finished pipeline cases into the dashboard and the phone job lists."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(r"d:\PROJECTS\AIML NEW")
CASES = ROOT / "artifacts/cases/dashboard_cases.csv"
MANIFEST = ROOT / "artifacts/splits/split_manifest.csv"
OUTPUTS = [
    ROOT / "cloudflare_pack/public/dashboard/seed.json",
    ROOT / "mobile/data/jobs.json",
    ROOT / "cloudflare_pack/public/mobile/data/jobs.json",
    ROOT / "web/mobile/jobs.json",
]


def number(value, default=None):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return default
    text = str(value).strip()
    if text == "" or text.lower() == "nan":
        return default
    return float(text)


def flag(value) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes"}


def status_of(row) -> str:
    text = str(row.get("dashboard_status", "")).strip().lower()
    if text in {"needs a person", "needs_person"} or flag(row.get("needs_person")):
        return "needs_person"
    return "queued"


def main() -> None:
    if not CASES.exists():
        raise SystemExit(
            "Download dashboard_cases.csv from Drive into artifacts/cases/dashboard_cases.csv first."
        )
    cases = pd.read_csv(CASES)
    manifest = pd.read_csv(MANIFEST).drop_duplicates("group_id")
    split_of = dict(zip(manifest["group_id"].astype(str), manifest["split"].astype(str)))
    jobs = []
    for row in cases.to_dict(orient="records"):
        group_id = str(row["group_id"])
        status = status_of(row)
        review = status == "needs_person"
        merge = str(row.get("merge_tag") or "").strip()
        if merge.lower() == "nan":
            merge = ""
        note = f"Possible duplicate of {merge}" if merge else ""
        lat = number(row.get("gps_lat"))
        lon = number(row.get("gps_lon"))
        impact = number(row.get("impact"), 0.0)
        job = {
            "group_id": group_id,
            "id": group_id,
            "case_id": str(row.get("case_id") or group_id),
            "merge_tag": merge,
            "split": split_of.get(group_id, "seed"),
            "class_slug": str(row["final_class"]),
            "urgency": int(number(row.get("urgency"), 1)),
            "impact": round(impact, 6),
            "impact_index": round(impact, 6),
            "area": number(row.get("area"), 0.0),
            "obstruction": number(row.get("obstruction"), 0.0),
            "depth": number(row.get("depth_contrast"), 0.0),
            "hazard": number(row.get("hazard"), 0.0),
            "human_review": review,
            "needs_person": review,
            "status": status,
            "quality_ok": flag(row.get("quality_ok")),
            "unsure_flag": flag(row.get("unsure_flag")),
            "auto_fine": False,
            "lat": lat,
            "lon": lon,
            "place": "",
            "note": note,
            "photo": None,
            "after_photo": None,
            "source": "pipeline",
        }
        jobs.append(job)
    payload = json.dumps(jobs, ensure_ascii=False)
    for path in OUTPUTS:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(payload, encoding="utf-8")
        print("wrote", path)
    needs = sum(1 for job in jobs if job["status"] == "needs_person")
    print("rows", len(jobs))
    print("needs_person", needs)
    print("queued", len(jobs) - needs)


if __name__ == "__main__":
    main()
