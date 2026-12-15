from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

from urbanrepair360.config import artifacts_dir, load_config, project_root, reports_dir


def _fig_dir() -> Path:
    d = reports_dir() / "eda" / "figures"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _save(fig: plt.Figure, name: str) -> Path:
    path = _fig_dir() / name
    fig.tight_layout()
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)
    return path


def run_eda(df: pd.DataFrame) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    paths["class_files"] = _bar_counts(df, "clean images after preprocess", "class_counts_files.png")
    stem = (
        df.groupby("class_slug")["unique_stem"]
        .nunique()
        .reset_index(name="n")
        .sort_values("n", ascending=False)
    )
    paths["class_stems"] = _bar_generic(stem, "unique stems (clean set)", "class_counts_stems.png")
    paths["quality"] = _quality(df)
    paths["license"] = _license(df)
    paths["resolution"] = _resolution(df)
    paths["blur"] = _blur(df)
    paths["group_sizes"] = _group_sizes(df)
    paths["gps"] = _gps(df)
    _leakage_tables(df)
    _write_mislabel_template(df)
    _review_gallery(df)
    _write_eda_readme(df, paths)
    return paths


def _bar_counts(df: pd.DataFrame, title: str, filename: str) -> Path:
    counts = df["class_slug"].value_counts().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(counts.index.astype(str), counts.values, color="#3b6d9a")
    ax.set_title(f"UrbanRepair360 — class counts ({title})")
    ax.set_ylabel("Images")
    ax.set_xlabel("class_slug")
    ax.tick_params(axis="x", rotation=35)
    for label in ax.get_xticklabels():
        label.set_ha("right")
    return _save(fig, filename)


def _bar_generic(table: pd.DataFrame, title: str, filename: str) -> Path:
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(table["class_slug"].astype(str), table["n"], color="#3b6d9a")
    ax.set_title(f"UrbanRepair360 — {title}")
    ax.set_ylabel("Unique stems")
    ax.set_xlabel("class_slug")
    ax.tick_params(axis="x", rotation=35)
    for label in ax.get_xticklabels():
        label.set_ha("right")
    return _save(fig, filename)


def _quality(df: pd.DataFrame) -> Path:
    ct = pd.crosstab(df["class_slug"], df["quality_tier"])
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ct.plot(kind="bar", stacked=True, ax=ax, colormap="tab10")
    ax.set_title("Source quality tags of kept images (blanks already removed)")
    ax.set_xlabel("class_slug")
    ax.set_ylabel("Images")
    ax.tick_params(axis="x", rotation=35)
    ax.legend(title="tier", bbox_to_anchor=(1.02, 1), loc="upper left")
    return _save(fig, "quality_tier_by_class.png")


def _license(df: pd.DataFrame) -> Path:
    counts = df["license_flag"].value_counts()
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.bar(counts.index.astype(str), counts.values, color="#6b7c59")
    ax.set_title("Filename provenance / licence flags")
    ax.set_ylabel("Images")
    ax.tick_params(axis="x", rotation=20)
    return _save(fig, "license_flags.png")


def _resolution(df: pd.DataFrame) -> Path:
    ok = df[df["readable"]].copy()
    if "aspect_ratio" not in ok.columns and {"width", "height"} <= set(ok.columns):
        ok["aspect_ratio"] = ok["width"] / ok["height"].replace(0, np.nan)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].hist(ok["width"].dropna(), bins=30, color="#3b6d9a")
    axes[0].set_title("Source width (px) of kept images")
    axes[0].set_xlabel("pixels")
    axes[0].set_ylabel("images")
    if "aspect_ratio" in ok.columns:
        axes[1].hist(ok["aspect_ratio"].dropna(), bins=30, color="#8c5a3c")
    axes[1].set_title("Aspect ratio (W/H)")
    axes[1].set_xlabel("ratio")
    return _save(fig, "resolution_aspect.png")


def _blur(df: pd.DataFrame) -> Path:
    ok = df[df["readable"]].copy()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].hist(ok["brightness_mean"].dropna(), bins=30, color="#3b6d9a")
    axes[0].set_title("Mean brightness")
    axes[0].set_xlabel("0–255")
    axes[0].set_ylabel("images")
    axes[1].hist(np.log1p(ok["laplacian_var"].dropna()), bins=30, color="#8c5a3c")
    axes[1].set_title("Blur proxy (log Laplacian variance)")
    axes[1].set_xlabel("log(1 + var)")
    return _save(fig, "brightness_blur.png")


def _group_sizes(df: pd.DataFrame) -> Path:
    sizes = df.groupby("group_id").size()
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(sizes, bins=range(1, int(sizes.max()) + 2), color="#3b6d9a", align="left")
    ax.set_title("Near-duplicate / augmentation group sizes")
    ax.set_xlabel("Images per group_id")
    ax.set_ylabel("Groups")
    return _save(fig, "group_size_histogram.png")


def _gps(df: pd.DataFrame) -> Path:
    gps = df[df["gps_in_filename"]].copy()
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    if len(gps):
        ax.scatter(gps["gps_lon"], gps["gps_lat"], s=8, alpha=0.45, c="#8c5a3c")
        ax.set_title("GPS parsed from littering filenames (US domain, not Sri Lanka)")
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
        ax.set_aspect("equal", adjustable="datalim")
    else:
        ax.set_title("No GPS tokens parsed from filenames")
    return _save(fig, "gps_scatter.png")


def _leakage_tables(df: pd.DataFrame) -> None:
    out = reports_dir() / "eda"
    out.mkdir(parents=True, exist_ok=True)
    sizes = (
        df.groupby(["class_slug", "group_id"])
        .size()
        .reset_index(name="n_images")
        .sort_values("n_images", ascending=False)
    )
    sizes.head(50).to_csv(out / "largest_duplicate_groups.csv", index=False)
    overlay_cols = [c for c in ["file_path", "class_slug", "overlay_score", "quality_tier"] if c in df.columns]
    overlay = df.loc[df["has_detector_overlay"], overlay_cols]
    overlay.to_csv(out / "detector_overlay_flags.csv", index=False)
    conflict = df.loc[
        df["label_conflict"],
        ["file_path", "class_slug", "unique_stem", "group_id"],
    ]
    conflict.to_csv(out / "cross_class_groups.csv", index=False)
    mixed = df[df["class_slug"] == "mixed_issues"]
    pothole_stems = set(df.loc[df["class_slug"] == "pothole", "unique_stem"])
    mixed_overlap = mixed[mixed["unique_stem"].isin(pothole_stems)]
    mixed_overlap[["file_path", "unique_stem"]].to_csv(
        out / "mixed_vs_pothole_stem_overlap.csv", index=False
    )


def _write_mislabel_template(df: pd.DataFrame) -> None:
    rng = np.random.RandomState(int(load_config()["project"]["seed"]))
    rows = []
    for slug, sub in df.groupby("class_slug"):
        prim = sub[sub["eval_primary"]].copy()
        if prim.empty:
            prim = sub
        n = min(24, len(prim))
        sample = prim.sample(n=n, random_state=rng)
        for rec in sample.itertuples(index=False):
            rows.append(
                {
                    "file_path": rec.file_path,
                    "class_slug": slug,
                    "quality_tier": rec.quality_tier,
                    "has_detector_overlay": rec.has_detector_overlay,
                    "gps_in_filename": rec.gps_in_filename,
                    "reviewer_ok": "",
                    "suggested_label": "",
                    "notes": "",
                }
            )
    path = reports_dir() / "eda" / "suspected_mislabels.csv"
    pd.DataFrame(rows).to_csv(path, index=False)


def _review_gallery(df: pd.DataFrame) -> None:
    import shutil

    cfg = load_config()
    data_root = project_root() / cfg["paths"]["data_dir"]
    rng = np.random.RandomState(int(cfg["project"]["seed"]))
    thumb_root = reports_dir() / "eda" / "review_thumbs"
    if thumb_root.exists():
        shutil.rmtree(thumb_root)
    thumb_root.mkdir(parents=True, exist_ok=True)
    sections = []
    for slug, sub in df.groupby("class_slug"):
        prim = sub[sub["eval_primary"] & sub["readable"]].copy()
        if prim.empty:
            prim = sub
        n = min(20, len(prim))
        sample = prim.sample(n=n, random_state=rng)
        rels = []
        dest_dir = thumb_root / slug
        dest_dir.mkdir(parents=True, exist_ok=True)
        for rec in sample.itertuples(index=False):
            processed = getattr(rec, "processed_path", None)
            if processed is None or (isinstance(processed, float) and pd.isna(processed)):
                processed = ""
            processed = str(processed).strip()
            src = project_root() / processed if processed and processed.lower() not in ("nan", "none") else data_root / rec.file_path
            if not Path(src).exists():
                src = data_root / rec.file_path
            dest = dest_dir / f"{Path(rec.file_path).stem[:80]}.jpg"
            try:
                with Image.open(src) as im:
                    im = im.convert("RGB")
                    im.thumbnail((160, 160))
                    im.save(dest, quality=85)
                rels.append((dest.relative_to(reports_dir() / "eda").as_posix(), rec.file_path))
            except OSError:
                continue
        cards = "".join(
            f'<figure><img src="{rel}" alt=""><figcaption>{orig}</figcaption></figure>'
            for rel, orig in rels
        )
        sections.append(f"<h2>{slug} (n={n})</h2><div class='grid'>{cards}</div>")
    html = """<!doctype html>
<html><head><meta charset="utf-8"><title>UrbanRepair360 review gallery</title>
<style>
body { font-family: Segoe UI, sans-serif; margin: 24px; color: #1b1b1b; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); gap: 12px; }
figure { margin: 0; }
img { width: 100%; height: 120px; object-fit: cover; background: #eee; }
figcaption { font-size: 10px; word-break: break-all; }
</style></head><body>
<h1>Clean-set review gallery (20 images / class)</h1>
<p>Thumbs come from data_processed/ (dropped blanks and visual copies are not shown). Mark remaining label issues in suspected_mislabels.csv.</p>
"""
    html += "\n".join(sections) + "</body></html>"
    (reports_dir() / "eda" / "review_gallery.html").write_text(html, encoding="utf-8")


def _write_eda_readme(df: pd.DataFrame, paths: dict[str, Path]) -> None:
    n_groups = df["group_id"].nunique()
    leak_groups = int((df.groupby("group_id")["class_slug"].nunique() > 1).sum())
    text = f"""# EDA outputs

Clean images only (after blank / mosaic / visual-duplicate drops). Official split: `artifacts/splits/split_manifest.csv`.

- Images: {len(df)}
- Groups: {n_groups}
- Cross-class groups: {leak_groups}
- GPS-in-name: {int(df['gps_in_filename'].sum())}
- Detector overlays: {int(df['has_detector_overlay'].sum())}

Figures:
{chr(10).join(f'- {p.name}' for p in paths.values())}

Review:
- `review_gallery.html` — 20 unique groups per class
- `suspected_mislabels.csv` — fill `reviewer_ok` / `suggested_label`
"""
    (reports_dir() / "eda" / "README.md").write_text(text, encoding="utf-8")
