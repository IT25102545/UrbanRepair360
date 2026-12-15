"""Blank urgency sheets. Test photos are excluded. Formula urgency is not included."""
import csv
import random
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(r"d:\PROJECTS\AIML NEW")
IMPACT = ROOT / "artifacts" / "metrics" / "fusion_impact" / "impact_index.csv"
MANIFEST = ROOT / "artifacts" / "splits" / "split_manifest.csv"
OUT = ROOT / "artifacts" / "labels" / "urgency"
PACKS = OUT / "packs"

VAL_LABELERS = ("fonseka", "weerasinghe")
TRAIN_LABELERS = ("samarakoon", "wimalasiri", "herath")
TRAIN_N = 150
SEED = 42

COLUMNS = ["group_id", "split", "class_slug", "image_file", "human_urgency", "note"]


def load_impact():
    rows = []
    with IMPACT.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["split"] == "test":
                continue
            rows.append(row)
    return rows


def load_paths():
    paths = {}
    with MANIFEST.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            flag = row["eval_primary"].strip().lower()
            if flag not in ("true", "1", "yes"):
                continue
            gid = row["group_id"]
            if gid not in paths:
                paths[gid] = row["processed_path"]
    return paths


def write_sheet(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for rec in records:
            writer.writerow(rec)


def pack(name, records):
    zip_path = PACKS / f"{name}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(OUT / f"{name}.csv", arcname=f"{name}.csv")
        missing = 0
        for rec in records:
            src = ROOT / rec["image_file"]
            if src.exists():
                zf.write(src, arcname=f"images/{Path(rec['image_file']).name}")
            else:
                missing += 1
    return zip_path, missing


def main():
    random.seed(SEED)
    paths = load_paths()
    rows = load_impact()
    val = [r for r in rows if r["split"] == "val"]
    train = [r for r in rows if r["split"] == "train"]

    def record(row):
        rel = paths.get(row["group_id"], "")
        return {
            "group_id": row["group_id"],
            "split": row["split"],
            "class_slug": row["class_slug"],
            "image_file": rel,
            "human_urgency": "",
            "note": "",
        }

    val_records = [record(r) for r in sorted(val, key=lambda r: r["group_id"])]
    for name in VAL_LABELERS:
        write_sheet(OUT / f"{name}_val_urgency.csv", val_records)

    by_class = defaultdict(list)
    for row in train:
        by_class[row["class_slug"]].append(row)
    picked = []
    # 150 photos, spread like the training class counts.
    quotas = {
        "littering_garbage": 23,
        "vandalism": 46,
        "broken_road_sign": 55,
        "damaged_road": 7,
        "illegal_parking": 5,
        "mixed_issues": 1,
        "pothole": 13,
    }
    for slug, quota in quotas.items():
        pool = by_class[slug][:]
        random.shuffle(pool)
        picked.extend(pool[:quota])
    random.shuffle(picked)
    buckets = {name: [] for name in TRAIN_LABELERS}
    for i, row in enumerate(picked):
        buckets[TRAIN_LABELERS[i % 3]].append(record(row))
    for name, recs in buckets.items():
        recs.sort(key=lambda r: r["group_id"])
        write_sheet(OUT / f"{name}_train_urgency.csv", recs)

    PACKS.mkdir(parents=True, exist_ok=True)
    print(f"val photos each {len(val_records)} for {', '.join(VAL_LABELERS)}")
    for name in VAL_LABELERS:
        zp, missing = pack(f"{name}_val_urgency", val_records)
        print(name, "zip", zp.name, "missing images", missing)
    for name, recs in buckets.items():
        zp, missing = pack(f"{name}_train_urgency", recs)
        print(name, len(recs), "zip", zp.name, "missing images", missing)


if __name__ == "__main__":
    main()
