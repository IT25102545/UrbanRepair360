"""Load the reviewed image set into the existing dashboard."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd

ROOT = Path(r"d:\PROJECTS\AIML NEW")
CASES = ROOT / "artifacts/cases/passed_cases.csv"
MANIFEST = ROOT / "artifacts/splits/split_manifest.csv"
SEED = ROOT / "cloudflare_pack/public/dashboard/seed.json"
SEED_JS = ROOT / "cloudflare_pack/public/dashboard/seed.js"
PHOTO_DIR = ROOT / "cloudflare_pack/public/dashboard/photos"
REPORT = ROOT / "reports/_dashboard_seed.txt"


def number(value, default=None):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return default
    text = str(value).strip()
    if text == "" or text.lower() == "nan":
        return default
    return float(text)


def flag(value) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes"}


def link_photo(group_id: str, image_path: str) -> str | None:
    source = Path(str(image_path))
    if not source.exists():
        return None
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    dest = PHOTO_DIR / f"{group_id}.jpg"
    if not dest.exists():
        try:
            os.link(source, dest)
        except OSError:
            dest.write_bytes(source.read_bytes())
    return f"./photos/{group_id}.jpg"


def main() -> None:
    cases = pd.read_csv(CASES)
    manifest = pd.read_csv(MANIFEST).drop_duplicates("group_id")
    gps = manifest.set_index(manifest["group_id"].astype(str))
    jobs = []
    missing_photo = 0
    with_gps = 0
    for row in cases.to_dict(orient="records"):
        group_id = str(row["group_id"])
        review = flag(row.get("needs_person"))
        impact = number(row.get("impact"), 0.0)
        lat = number(row.get("lat"))
        lon = number(row.get("lon"))
        if group_id in gps.index:
            if lat is None:
                lat = number(gps.at[group_id, "gps_lat"])
            if lon is None:
                lon = number(gps.at[group_id, "gps_lon"])
        if lat is not None and lon is not None:
            with_gps += 1
        photo = link_photo(group_id, row.get("image_path"))
        if photo is None:
            missing_photo += 1
        final_class = str(row.get("final_class") or row.get("class_slug"))
        jobs.append(
            {
                "group_id": group_id,
                "id": group_id,
                "split": str(row.get("split") or "train"),
                "class_slug": final_class,
                "class_confidence": number(row.get("class_confidence")),
                "urgency": int(number(row.get("urgency"), 1)),
                "impact": round(impact, 6),
                "impact_index": round(impact, 6),
                "area": round(number(row.get("area"), 0.0), 6),
                "obstruction": round(number(row.get("obstruction"), 0.0), 6),
                "depth": round(number(row.get("depth_contrast"), 0.0), 6),
                "hazard": number(row.get("hazard"), 0.0),
                "human_review": review,
                "needs_person": review,
                "unsure_flag": flag(row.get("unsure_flag")),
                "quality_ok": flag(row.get("quality_ok", True)),
                "status": "needs_person" if review else "queued",
                "auto_fine": False,
                "lat": lat,
                "lon": lon,
                "place": "",
                "note": "",
                "photo": photo,
                "after_photo": None,
                "source": "image_set",
            }
        )
    payload = json.dumps(jobs, ensure_ascii=False)
    SEED.write_text(payload, encoding="utf-8")
    SEED_JS.write_text("window.UR360_SEED = " + payload + ";\n", encoding="utf-8")
    needs = sum(1 for job in jobs if job["status"] == "needs_person")
    lines = [
        f"rows {len(jobs)}",
        f"needs_person {needs}",
        f"queued {len(jobs) - needs}",
        f"photos {len(jobs) - missing_photo}",
        f"missing_photo {missing_photo}",
        f"with_gps {with_gps}",
        f"seed {SEED}",
    ]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
