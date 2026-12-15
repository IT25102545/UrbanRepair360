"""Build a clean UrbanRepair360 viva folder: Phase 1 keeps split CSVs; later phases keep code + light results only."""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

ROOT = Path(r"d:\PROJECTS\AIML NEW")
OUT = ROOT / "UrbanRepair360_Viva_Clean"
ZIP_OUT = Path(r"c:\Users\User\Downloads\UrbanRepair360_Viva_Clean.zip")

SKIP_NAMES = {
    ".gitkeep",
    ".local_inbox.json",
    "weerasinghe_run.log",
    "metrics-20261004T044413Z-1-001.zip",
}
SKIP_SUFFIXES = {".pt", ".pth", ".ckpt", ".onnx", ".safetensors"}
SKIP_DIR_NAMES = {"rejected_thumbs", "__pycache__", ".ipynb_checkpoints", "thumbs"}


def copy_file(src: Path, dst: Path) -> None:
    if not src.exists() or not src.is_file():
        return
    if src.name in SKIP_NAMES or src.suffix.lower() in SKIP_SUFFIXES:
        return
    if src.stat().st_size > 8_000_000 and src.suffix.lower() in {".html", ".zip"}:
        # Skip huge embedded dashboard / image zips
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def copy_tree_light(src: Path, dst: Path, *, max_file_mb: float = 8.0) -> int:
    n = 0
    if not src.exists():
        return 0
    for path in src.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        if path.name in SKIP_NAMES or path.suffix.lower() in SKIP_SUFFIXES:
            continue
        if path.stat().st_size > max_file_mb * 1_000_000:
            continue
        rel = path.relative_to(src)
        copy_file(path, dst / rel)
        n += 1
    return n


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8")


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    # ---------- root docs ----------
    write(
        OUT / "00_START_HERE.md",
        """
# UrbanRepair360 · Clean Viva Pack (Group 23)

This folder is a **clean copy for viva**. It is not the full research hard disk.

## What is included
- **Phase 1:** frozen split CSV files (needed to prove the data split)
- **Later phases:** code + result tables/metrics only
- **No** raw image folders, **no** Colab `.pt` weights, **no** virtualenv

## Open order in viva
1. `00_START_HERE.md` (this file)
2. `RESEARCH_PROTOCOL.md`
3. Phase folders `01` → `08`
4. Live demo: https://urbanrepair360.pages.dev/
5. Optional: `docs/UrbanRepair360_Viva_System_Guide.docx`

## Team
| ID | Member | Main work |
|----|--------|-----------|
| IT25102545 | Samarakoon (Leader) | Audit features, RF, urgency fusion, dashboard |
| IT25102546 | Fonseka | GPS/LogReg, ConvNeXt V2, DeepLabV3+ |
| IT25102547 | Weerasinghe | Grouping/duplicates, DINOv2, YOLO-seg |
| IT25102543 | Wimalasiri | Letterbox/SigLIP, SegFormer, conformal |
| IT25102548 | Herath | Taxonomy, ViT-B/16, Depth Anything |

## Key locked numbers
- Modelling set: **4,452** images
- Split: train **2893** / val **667** / calibration **445** / test **447**
- Best classifier: ViT-B/16 test macro-F1 **0.858**
- Best segmentation damage IoU (test): DeepLabV3+ **0.581**
""",
    )

    for name in ("RESEARCH_PROTOCOL.md", "requirements.txt", "requirements-colab.txt"):
        src = ROOT / name
        if src.exists():
            copy_file(src, OUT / name)

    # Short README
    write(
        OUT / "README.md",
        """
# UrbanRepair360 · Viva Clean Copy

Municipal still-image pipeline: classify street issues, localize damage, estimate urgency, add human review, and show a mobile/dashboard demo.

Primary metric: **macro-F1** (classification), **mIoU / damage IoU** (segmentation).

Start at `00_START_HERE.md`.
""",
    )

    # ---------- Phase 1: Data + Split (KEEP CSV) ----------
    p1 = OUT / "01_Data_Audit_Split"
    write(
        p1 / "README.md",
        """
# Phase 1 · Data audit, grouping, and frozen split

## Why this phase matters
Before any model, we cleaned junk images and froze a **grouped split** so the same scene cannot leak into train and test.

## Files to show in viva
- `splits/split_manifest.csv` → official frozen split (main file)
- `splits/split_manifest_eval_primary.csv` → primary evaluation rows only
- `splits/split_summary.csv` → counts by split/class
- `splits/grouped_split_leakage_check.csv` → proves 0 group leakage

## Code
Python modules used to build the audit, groups, and split.
""",
    )
    for name in (
        "split_manifest.csv",
        "split_manifest_eval_primary.csv",
        "split_summary.csv",
        "grouped_split_leakage_check.csv",
        "train_extra_augs.csv",
        "random_split_leakage_ablation.csv",
    ):
        copy_file(ROOT / "artifacts" / "splits" / name, p1 / "splits" / name)

    # Keep compact audit summaries (not full huge if too big - image_index is OK ~few MB)
    for name in ("groups.csv", "unreadable.csv"):
        copy_file(ROOT / "artifacts" / "audit" / name, p1 / "audit" / name)
    # image_index can be large but useful; copy if under 10MB
    idx = ROOT / "artifacts" / "audit" / "image_index.csv"
    if idx.exists() and idx.stat().st_size <= 10_000_000:
        copy_file(idx, p1 / "audit" / "image_index.csv")

    for name in ("image_decisions.csv", "exclusion_summary.csv", "PREPROCESS_REPORT.md", "ADVANCE_REPORT.md"):
        copy_file(ROOT / "artifacts" / "preprocess" / name, p1 / "preprocess" / name)

    for rel in (
        "src/urbanrepair360/data/audit.py",
        "src/urbanrepair360/data/grouping.py",
        "src/urbanrepair360/data/split.py",
        "src/urbanrepair360/data/preprocess.py",
        "src/urbanrepair360/config.py",
        "scripts/run_audit.py",
        "scripts/run_split.py",
        "scripts/run_preprocess.py",
        "configs/project.yaml",
    ):
        copy_file(ROOT / rel, p1 / "code" / Path(rel).name)

    # ---------- Phase 2: Preprocessing member steps (code + results) ----------
    p2 = OUT / "02_Preprocessing"
    write(
        p2 / "README.md",
        """
# Phase 2 · Preprocessing (code + results only)

Member data steps after the frozen split:
1. Missing GPS (Fonseka)
2. Outlier / junk handling (Weerasinghe)
3. Letterbox normalisation (Wimalasiri)
4. Encoding / taxonomy (Herath)
5. Feature engineering (Samarakoon)

No raw photos are included here.
""",
    )
    copy_tree_light(ROOT / "members", p2 / "member_steps")
    copy_file(ROOT / "artifacts" / "preprocess" / "norm_stats.json", p2 / "results" / "norm_stats.json")
    for rel in (
        "src/urbanrepair360/data/gps.py",
        "src/urbanrepair360/data/letterbox.py",
        "src/urbanrepair360/data/transforms.py",
        "src/urbanrepair360/data/taxonomy.py",
        "src/urbanrepair360/data/quality.py",
        "src/urbanrepair360/data/hashes.py",
        "src/urbanrepair360/data/advance.py",
    ):
        copy_file(ROOT / rel, p2 / "code" / Path(rel).name)

    # ---------- Phase 3: Baselines ----------
    p3 = OUT / "03_Baselines"
    write(
        p3 / "README.md",
        """
# Phase 3 · Classical baselines (code + results)

- Heuristic baseline
- Logistic Regression (Fonseka) · test macro-F1 ≈ 0.373
- Random Forest (Samarakoon line) · test macro-F1 ≈ 0.510

These weak-but-honest baselines prove deep models are actually improving results.
""",
    )
    for rel in (
        "src/urbanrepair360/models/heuristic.py",
        "src/urbanrepair360/models/fonseka_logreg.py",
        "src/urbanrepair360/models/weerasinghe_forest.py",
        "src/urbanrepair360/eval/metrics.py",
        "scripts/run_heuristic_baseline.py",
        "scripts/run_fonseka_logreg.py",
        "scripts/run_weerasinghe_forest.py",
    ):
        copy_file(ROOT / rel, p3 / "code" / Path(rel).name)
    copy_tree_light(ROOT / "artifacts" / "metrics" / "fonseka_logreg", p3 / "results" / "fonseka_logreg")
    copy_tree_light(ROOT / "artifacts" / "metrics" / "weerasinghe_forest", p3 / "results" / "weerasinghe_forest")
    copy_file(ROOT / "artifacts" / "metrics" / "heuristic_baseline.json", p3 / "results" / "heuristic_baseline.json")
    copy_file(
        ROOT / "artifacts" / "metrics" / "heuristic_baseline_test_predictions.csv",
        p3 / "results" / "heuristic_baseline_test_predictions.csv",
    )

    # ---------- Phase 4: Classification ----------
    p4 = OUT / "04_Classification"
    write(
        p4 / "README.md",
        """
# Phase 4 · Deep classifiers (notebooks + metrics only)

| Model | Owner | Test macro-F1 |
|-------|-------|---------------|
| ViT-B/16 | Herath | **0.858** |
| SigLIP | Wimalasiri | 0.825 |
| DINOv2 | Weerasinghe | 0.783 |
| ConvNeXt V2 | Fonseka | 0.762 |

Weights (`.pt`) are **not** included (too large for viva pack). Metrics JSON/CSV are included.
""",
    )
    for nb in (
        "01_fonseka_convnextv2.ipynb",
        "02_weerasinghe_dinov2.ipynb",
        "03_wimalasiri_siglip.ipynb",
        "04_herath_vit.ipynb",
        "colab_t4_training.ipynb",
    ):
        src = ROOT / "notebooks" / "members" / nb
        if not src.exists() and nb == "colab_t4_training.ipynb":
            src = ROOT / "notebooks" / nb
        copy_file(src, p4 / "notebooks" / nb)
    for folder in ("clf_herath", "clf_wimalasiri", "clf_weerasinghe", "clf_fonseka"):
        copy_tree_light(ROOT / "artifacts" / "metrics" / folder, p4 / "results" / folder)

    # ---------- Phase 5: Segmentation ----------
    p5 = OUT / "05_Segmentation"
    write(
        p5 / "README.md",
        """
# Phase 5 · Segmentation (notebooks + metrics only)

| Model | Owner | Test damage IoU | Test mIoU |
|-------|-------|-----------------|-----------|
| DeepLabV3+ | Fonseka | **0.581** | **0.691** |
| SegFormer-B2 | Wimalasiri | 0.575 | 0.667 |
| YOLOv8n-seg | Weerasinghe | 0.485 | 0.558 |

Trained on the smaller human-checked mask subset. No `.pt` weights in this pack.
""",
    )
    for nb in (
        "05_sam2_group_masking.ipynb",
        "06_sam2_masking_no_drive.ipynb",
        "07_fonseka_deeplabv3.ipynb",
        "08_weerasinghe_yolov8seg.ipynb",
        "09_wimalasiri_segformer_b2.ipynb",
    ):
        copy_file(ROOT / "notebooks" / "members" / nb, p5 / "notebooks" / nb)
    for folder in ("deeplabv3_fonseka", "segformer_b2_wimalasiri", "yolov8seg_weerasinghe"):
        copy_tree_light(ROOT / "artifacts" / "metrics" / folder, p5 / "results" / folder)

    # ---------- Phase 6: Depth + Urgency ----------
    p6 = OUT / "06_Geometry_Urgency"
    write(
        p6 / "README.md",
        """
# Phase 6 · Geometry and urgency (code/notebooks + results)

- Depth Anything V2 (Herath): **relative depth only** (not centimetre depth)
- Urgency fusion formula (Samarakoon): hazard 0.40 · area 0.25 · obstruction 0.20 · depth contrast 0.15
- Human urgency label CSVs (no image zips)

Dashboard still uses the transparent formula urgency.
""",
    )
    for nb in ("10_herath_depth_anything_v2.ipynb", "11_fusion_impact_index.ipynb", "15_urgency_label_colab.ipynb"):
        copy_file(ROOT / "notebooks" / "members" / nb, p6 / "notebooks" / nb)
    copy_tree_light(ROOT / "artifacts" / "metrics" / "depth_anything_v2_herath", p6 / "results" / "depth_anything_v2_herath")
    copy_tree_light(ROOT / "artifacts" / "metrics" / "fusion_impact", p6 / "results" / "fusion_impact")
    copy_tree_light(ROOT / "artifacts" / "metrics" / "fusion_learned", p6 / "results" / "fusion_learned")
    urg = ROOT / "artifacts" / "labels" / "urgency"
    if urg.exists():
        for path in urg.glob("*.csv"):
            copy_file(path, p6 / "results" / "urgency_labels" / path.name)

    # ---------- Phase 7: Uncertainty + Duplicates ----------
    p7 = OUT / "07_Uncertainty_Duplicates"
    write(
        p7 / "README.md",
        """
# Phase 7 · Uncertainty and duplicates (notebooks + results)

- Split conformal prediction (Wimalasiri): high coverage, but singleton sets (honest limitation)
- Duplicate-merge candidates (Weerasinghe): same class + nearby GPS / similar embedding

Human-review rule still matters: **Needs a person** for illegal parking / high urgency.
""",
    )
    for nb in ("12_wimalasiri_conformal.ipynb", "13_weerasinghe_duplicate_merge.ipynb"):
        copy_file(ROOT / "notebooks" / "members" / nb, p7 / "notebooks" / nb)
    copy_tree_light(ROOT / "artifacts" / "metrics" / "conformal_wimalasiri", p7 / "results" / "conformal_wimalasiri")
    copy_tree_light(
        ROOT / "artifacts" / "metrics" / "duplicate_merge_weerasinghe",
        p7 / "results" / "duplicate_merge_weerasinghe",
    )

    # ---------- Phase 8: Dashboard / online demo ----------
    p8 = OUT / "08_Dashboard_Online_Demo"
    write(
        p8 / "README.md",
        """
# Phase 8 · Dashboard and online demo

Clean Cloudflare pack (mobile + dashboard + `/api/jobs`).

## Live links
- https://urbanrepair360.pages.dev/
- https://urbanrepair360.pages.dev/mobile/
- https://urbanrepair360.pages.dev/dashboard/

## Local preview
```bash
cd cloudflare_pack
python local_server.py
```
Then open http://127.0.0.1:8788/

## Notebook
`14_samarakoon_dashboard.ipynb` documents the officer dashboard work.
""",
    )
    copy_file(ROOT / "notebooks" / "members" / "14_samarakoon_dashboard.ipynb", p8 / "notebooks" / "14_samarakoon_dashboard.ipynb")
    copy_tree_light(ROOT / "cloudflare_pack", p8 / "cloudflare_pack", max_file_mb=5.0)

    # ---------- docs ----------
    docs = OUT / "docs"
    for name in (
        "UrbanRepair360_Viva_System_Guide.docx",
        "UrbanRepair360_Research.docx",
    ):
        for base in (ROOT / "reports", Path(r"c:\Users\User\Downloads")):
            src = base / name
            if src.exists() and src.stat().st_size < 20_000_000:
                copy_file(src, docs / name)
                break
    # EDA notebook
    copy_file(ROOT / "notebooks" / "01_eda.ipynb", OUT / "02_Preprocessing" / "notebooks" / "01_eda.ipynb")

    # ---------- folder map ----------
    write(
        OUT / "FOLDER_MAP.txt",
        """
UrbanRepair360_Viva_Clean/
  00_START_HERE.md
  README.md
  RESEARCH_PROTOCOL.md
  01_Data_Audit_Split/          <-- Phase 1: KEEP split CSV + audit/split code
  02_Preprocessing/             <-- code + tables/figures only
  03_Baselines/                 <-- code + metrics
  04_Classification/            <-- notebooks + metrics (no .pt)
  05_Segmentation/              <-- notebooks + metrics (no .pt)
  06_Geometry_Urgency/          <-- notebooks + results + urgency CSVs
  07_Uncertainty_Duplicates/    <-- notebooks + results
  08_Dashboard_Online_Demo/     <-- cloudflare pack + dashboard notebook
  docs/                         <-- viva Word guide (if available)
""",
    )

    # zip
    if ZIP_OUT.exists():
        ZIP_OUT.unlink()
    with zipfile.ZipFile(ZIP_OUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in OUT.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(OUT.parent).as_posix())

    files = [p for p in OUT.rglob("*") if p.is_file()]
    size = sum(p.stat().st_size for p in files)
    print("folder", OUT)
    print("files", len(files))
    print("MB", round(size / 1e6, 2))
    print("zip", ZIP_OUT, round(ZIP_OUT.stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
