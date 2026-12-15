"""Two image zips for the urgency Colab: shared val photos, split train photos."""
import csv
import zipfile
from pathlib import Path

ROOT = Path(r"d:\PROJECTS\AIML NEW")
LABELS = ROOT / "artifacts" / "labels" / "urgency"
SHARE = LABELS / "share"

VAL_SRC = LABELS / "fonseka_val_urgency.csv"
TRAIN_SRCS = [
    LABELS / "samarakoon_train_urgency.csv",
    LABELS / "wimalasiri_train_urgency.csv",
    LABELS / "herath_train_urgency.csv",
]


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    val = read_rows(VAL_SRC)
    train = []
    for path in TRAIN_SRCS:
        train.extend(read_rows(path))
    train.sort(key=lambda row: row["group_id"])
    packs = {
        "fonseka": val + train[0::2],
        "weerasinghe": val + train[1::2],
    }
    SHARE.mkdir(parents=True, exist_ok=True)
    for person, rows in packs.items():
        zip_path = SHARE / f"{person}_urgency_images.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            lines = ["pack,group_id,split,class_slug,image_file\n"]
            for row in rows:
                src = ROOT / row["image_file"]
                if not src.exists():
                    raise SystemExit(f"missing {src}")
                image_name = f"images/{src.name}"
                zf.write(src, arcname=image_name)
                lines.append(
                    f"{person},{row['group_id']},{row['split']},{row['class_slug']},{image_name}\n"
                )
            zf.writestr("list.csv", "".join(lines))
        n_val = sum(1 for row in rows if row["split"] == "val")
        n_train = sum(1 for row in rows if row["split"] == "train")
        print(person, "val", n_val, "train", n_train, "zip", zip_path.name, zip_path.stat().st_size)


if __name__ == "__main__":
    main()
