"""Pack each member's 240 images into a small zip (no Google Drive needed)."""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ASSIGN = ROOT / "artifacts/masks/assignments"
OUT = ROOT / "artifacts/masks/packs"
DATA = ROOT / "data_processed"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    members = ["fonseka", "weerasinghe", "wimalasiri", "herath", "samarakoon"]
    for name in members:
        csv_path = ASSIGN / f"{name}.csv"
        df = pd.read_csv(csv_path)
        if df.empty:
            print(f"{name}: 0 images (skip zip)")
            continue
        pack_dir = OUT / name
        img_dir = pack_dir / "images"
        if pack_dir.exists():
            shutil.rmtree(pack_dir)
        img_dir.mkdir(parents=True)
        rows = []
        missing = 0
        for _, row in df.iterrows():
            src = ROOT / str(row.processed_path)
            dst = img_dir / f"{row.group_id}.jpg"
            if not src.exists():
                missing += 1
                continue
            shutil.copy2(src, dst)
            rows.append(
                {
                    "mask_id": row.mask_id,
                    "group_id": row.group_id,
                    "class_slug": row.class_slug,
                    "split": row.split,
                    "file": f"images/{row.group_id}.jpg",
                }
            )
        pd.DataFrame(rows).to_csv(pack_dir / "list.csv", index=False)
        zip_path = OUT / f"mask_pack_{name}.zip"
        if zip_path.exists():
            zip_path.unlink()
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in pack_dir.rglob("*"):
                if f.is_file():
                    zf.write(f, f.relative_to(pack_dir))
        mb = zip_path.stat().st_size / 1e6
        print(f"{name}: {len(rows)} images, missing={missing}, {mb:.1f} MB -> {zip_path.name}")


if __name__ == "__main__":
    main()
