"""Build Colab notebooks that pass masks through YOLOv8, SegFormer, DeepLab, and fusion."""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(r"d:\PROJECTS\AIML NEW\notebooks\colab_export")

DRIVE = r'''import time
from pathlib import Path
from google.colab import auth, drive
from googleapiclient.discovery import build

DRIVE_ROOT = "/content/drive/MyDrive/UrbanRepair360"
drive.mount("/content/drive")
auth.authenticate_user()
svc = build("drive", "v3")

def find_folder_id():
    queries = [
        "name='UrbanRepair360' and mimeType='application/vnd.google-apps.folder' and trashed=false and sharedWithMe=true",
        "name='UrbanRepair360' and mimeType='application/vnd.google-apps.folder' and trashed=false",
    ]
    for query in queries:
        files = svc.files().list(
            q=query, pageSize=10, fields="files(id,name)",
            includeItemsFromAllDrives=True, supportsAllDrives=True,
        ).execute().get("files") or []
        if files:
            return files[0]["id"]
    return None

folder_id = find_folder_id()
assert folder_id, "Share UrbanRepair360 with this Gmail as Editor."
already = svc.files().list(
    q="name='UrbanRepair360' and mimeType='application/vnd.google-apps.shortcut' and trashed=false and 'root' in parents",
    fields="files(id)",
).execute().get("files") or []
if not already:
    svc.files().create(body={
        "name": "UrbanRepair360",
        "mimeType": "application/vnd.google-apps.shortcut",
        "parents": ["root"],
        "shortcutDetails": {"targetId": folder_id},
    }, fields="id").execute()
    print("Linked Shared with me -> My Drive/UrbanRepair360")

drive.mount("/content/drive", force_remount=True)
ROOT = Path(DRIVE_ROOT)
print("Drive connected:", ROOT)
'''

CASES = r'''import pandas as pd

CLASS_ORDER = [
    "littering_garbage", "vandalism", "broken_road_sign", "damaged_road",
    "illegal_parking", "mixed_issues", "pothole",
]
SIZE = 256
manifest = pd.read_csv(ROOT / "artifacts/splits/split_manifest.csv")
final = pd.read_csv(ROOT / "artifacts/cases/final_class.csv")
manifest = manifest.drop_duplicates("group_id")
df = manifest.merge(final, on="group_id", how="inner")
df["approved_mask"] = df["group_id"].map(lambda g: str(ROOT / "artifacts/masks/png" / f"{g}.png"))
df["image_file"] = df["processed_path"].map(lambda p: str(ROOT / p))
df = df[df["approved_mask"].map(lambda p: Path(p).exists())].copy()
df = df[df["image_file"].map(lambda p: Path(p).exists())].reset_index(drop=True)
print(df.groupby("split").size())
print("cases with an approved mask", len(df))
assert (df["split"] == "train").any(), "No training rows have an approved mask."
assert set(CLASS_ORDER).issubset(df.columns), "final_class.csv is missing class score columns."
'''

TRAIN = r'''import json
from copy import deepcopy

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image

assert torch.cuda.is_available(), "Runtime -> Change runtime type -> T4 GPU, then run this cell again."
print("GPU", torch.cuda.get_device_name(0))
torch.manual_seed(42)

class PassHead(nn.Module):
    """Reads the frozen model scores, the previous mask, and the 7 class scores."""

    def __init__(self):
        super().__init__()
        self.conv = nn.Conv2d(2 + 1 + 7, 2, kernel_size=1)
        with torch.no_grad():
            self.conv.weight.zero_()
            self.conv.bias.zero_()
            self.conv.weight[0, 0, 0, 0] = 1.0
            self.conv.weight[1, 1, 0, 0] = 1.0

    def forward(self, old_logits, prev_mask, class_probs):
        batch, _, height, width = old_logits.shape
        classes = class_probs[:, :, None, None].expand(batch, 7, height, width)
        return self.conv(torch.cat([old_logits, prev_mask, classes], dim=1))

def read_mask(path, coarse):
    image = Image.open(path).convert("L")
    if coarse:
        image = image.resize((coarse, coarse), Image.NEAREST)
    image = image.resize((SIZE, SIZE), Image.NEAREST)
    return (np.array(image) > 127).astype(np.float32)

def damage_iou(pred, target):
    pred = pred.bool()
    target = target.bool()
    inter = (pred & target).sum().item()
    union = (pred | target).sum().item()
    return inter / max(union, 1)

print("Reading photos. This is the slow part. The new layer trains after the cache.")
old_list, prev_list, class_list, target_list = [], [], [], []
for index, row in df.iterrows():
    logits = photo_logits(row)
    prev = read_mask(PREV_MASK(row), COARSE)
    target = read_mask(row.approved_mask, None)
    scores = row[CLASS_ORDER].to_numpy(dtype=np.float32)
    old_list.append(logits)
    prev_list.append(prev)
    class_list.append(scores)
    target_list.append(target.astype(np.int64))
    done = index + 1
    if done == 1 or done % 25 == 0 or done == len(df):
        print(f"photos {done}/{len(df)}")

old_all = torch.from_numpy(np.stack(old_list))
prev_all = torch.from_numpy(np.stack(prev_list))[:, None]
class_all = torch.from_numpy(np.stack(class_list))
target_all = torch.from_numpy(np.stack(target_list))
train_idx = torch.tensor(df.index[df["split"] == "train"].to_numpy())
val_idx = torch.tensor(df.index[df["split"] == "val"].to_numpy())
test_idx = torch.tensor(df.index[df["split"] == "test"].to_numpy())

head = PassHead().cuda()
opt = torch.optim.AdamW(head.parameters(), lr=1e-3)
weights = torch.tensor([0.3, 0.7], device="cuda")

def run_split(indexes):
    head.eval()
    if len(indexes) == 0:
        return float("nan")
    inter = union = 0.0
    with torch.no_grad():
        for start in range(0, len(indexes), 32):
            choose = indexes[start:start + 32]
            logits = head(
                old_all[choose].cuda(),
                prev_all[choose].cuda(),
                class_all[choose].cuda(),
            )
            pred = logits.argmax(1).cpu()
            target = target_all[choose]
            inter += (pred.bool() & target.bool()).sum().item()
            union += (pred.bool() | target.bool()).sum().item()
    return inter / max(union, 1)

best_score = -1.0
best_state = None
for epoch in range(1, 4):
    head.train()
    order = train_idx[torch.randperm(len(train_idx))]
    total = seen = 0
    for start in range(0, len(order), 32):
        choose = order[start:start + 32]
        opt.zero_grad(set_to_none=True)
        logits = head(
            old_all[choose].cuda(),
            prev_all[choose].cuda(),
            class_all[choose].cuda(),
        )
        loss = F.cross_entropy(logits, target_all[choose].cuda(), weight=weights)
        loss.backward()
        opt.step()
        total += float(loss) * len(choose)
        seen += len(choose)
    val_iou = run_split(val_idx)
    print({"epoch": epoch, "train_loss": total / max(seen, 1), "val_damage_iou": val_iou})
    if val_iou > best_score:
        best_score = val_iou
        best_state = deepcopy(head.state_dict())
        print("  kept this layer")

head.load_state_dict(best_state)
test_iou = run_split(test_idx)
print("test damage IoU", test_iou)

out_dir = ROOT / OUT_MASKS
out_dir.mkdir(parents=True, exist_ok=True)
head.eval()
with torch.no_grad():
    for start in range(0, len(df), 32):
        logits = head(old_all[start:start + 32].cuda(), prev_all[start:start + 32].cuda(), class_all[start:start + 32].cuda())
        preds = logits.argmax(1).cpu().numpy()
        for offset, pred in enumerate(preds):
            row = df.iloc[start + offset]
            approved = Image.open(row.approved_mask)
            mask = Image.fromarray((pred * 255).astype(np.uint8)).resize(approved.size, Image.NEAREST)
            mask.save(out_dir / f"{row.group_id}.png")
        print(f"saved masks {min(start + 32, len(df))}/{len(df)}")

weight_path = ROOT / OUT_HEAD
weight_path.parent.mkdir(parents=True, exist_ok=True)
torch.save({"head": best_state, "val_damage_iou": best_score, "test_damage_iou": test_iou}, weight_path)
report = {
    "n": int(len(df)),
    "val_damage_iou": None if best_score < 0 else float(best_score),
    "test_damage_iou": None if test_iou != test_iou else float(test_iou),
    "masks": OUT_MASKS,
}
(ROOT / OUT_REPORT).write_text(json.dumps(report, indent=2))
print("wrote", out_dir)
print("wrote", ROOT / OUT_REPORT)
'''

YOLO_MODEL = r'''import numpy as np
import torch
from PIL import Image
from ultralytics import YOLO

CKPT = ROOT / "artifacts/metrics/yolov8seg_weerasinghe/best.pt"
assert CKPT.exists(), "Upload artifacts/metrics/yolov8seg_weerasinghe/best.pt to Drive."
yolo = YOLO(str(CKPT))
COARSE = 32
OUT_MASKS = "artifacts/masks/mask_1"
OUT_HEAD = "artifacts/metrics/yolov8seg_weerasinghe/pass_head.pt"
OUT_REPORT = "artifacts/cases/mask_1_metrics.json"

def PREV_MASK(row):
    return row.approved_mask

def photo_logits(row):
    image = Image.open(row.image_file).convert("RGB").resize((SIZE, SIZE), Image.BILINEAR)
    pred = yolo.predict(np.array(image), imgsz=SIZE, verbose=False, device=0)[0]
    if pred.masks is None:
        score = np.zeros((SIZE, SIZE), np.float32)
    else:
        score = pred.masks.data.detach().cpu().numpy().max(axis=0).astype(np.float32)
        if score.shape != (SIZE, SIZE):
            gray = Image.fromarray((np.clip(score, 0, 1) * 255).astype(np.uint8))
            score = np.array(gray.resize((SIZE, SIZE), Image.BILINEAR), dtype=np.float32) / 255.0
    score = np.clip(score, 1e-4, 1 - 1e-4)
    logit = np.log(score / (1 - score)).astype(np.float32)
    return np.stack([-logit, logit], axis=0)
'''

SEGFORMER_MODEL = r'''import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from transformers import SegformerForSemanticSegmentation

CKPT = ROOT / "artifacts/metrics/segformer_b2_wimalasiri/best.pt"
assert CKPT.exists(), "Upload artifacts/metrics/segformer_b2_wimalasiri/best.pt to Drive."
frozen = SegformerForSemanticSegmentation.from_pretrained(
    "nvidia/mit-b2", num_labels=2, ignore_mismatched_sizes=True,
)
frozen.load_state_dict(torch.load(CKPT, map_location="cpu", weights_only=True))
frozen.eval().cuda()
for parameter in frozen.parameters():
    parameter.requires_grad = False
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
COARSE = None
OUT_MASKS = "artifacts/masks/mask_2"
OUT_HEAD = "artifacts/metrics/segformer_b2_wimalasiri/pass_head.pt"
OUT_REPORT = "artifacts/cases/mask_2_metrics.json"

def PREV_MASK(row):
    path = ROOT / "artifacts/masks/mask_1" / f"{row.group_id}.png"
    assert path.exists(), "Run the YOLOv8 notebook first. Missing " + row.group_id
    return path

def photo_logits(row):
    image = Image.open(row.image_file).convert("RGB").resize((SIZE, SIZE), Image.BILINEAR)
    pixels = torch.from_numpy(np.array(image)).permute(2, 0, 1).float().unsqueeze(0) / 255.0
    pixels = (pixels - MEAN) / STD
    with torch.no_grad():
        logits = frozen(pixel_values=pixels.cuda()).logits
        logits = F.interpolate(logits, size=(SIZE, SIZE), mode="bilinear", align_corners=False)
    return logits[0].detach().cpu().numpy().astype(np.float32)
'''

DEEPLAB_MODEL = r'''import numpy as np
import segmentation_models_pytorch as smp
import torch
import torch.nn.functional as F
from PIL import Image

CKPT = ROOT / "artifacts/metrics/deeplabv3_fonseka/best.pt"
assert CKPT.exists(), "Upload artifacts/metrics/deeplabv3_fonseka/best.pt to Drive."
frozen = smp.DeepLabV3Plus(encoder_name="resnet50", encoder_weights=None, in_channels=3, classes=2)
frozen.load_state_dict(torch.load(CKPT, map_location="cpu", weights_only=True))
frozen.eval().cuda()
for parameter in frozen.parameters():
    parameter.requires_grad = False
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
COARSE = None
OUT_MASKS = "artifacts/masks/mask_3"
OUT_HEAD = "artifacts/metrics/deeplabv3_fonseka/pass_head.pt"
OUT_REPORT = "artifacts/cases/mask_3_metrics.json"

def PREV_MASK(row):
    path = ROOT / "artifacts/masks/mask_2" / f"{row.group_id}.png"
    assert path.exists(), "Run the SegFormer notebook first. Missing " + row.group_id
    return path

def photo_logits(row):
    image = Image.open(row.image_file).convert("RGB").resize((SIZE, SIZE), Image.BILINEAR)
    pixels = torch.from_numpy(np.array(image)).permute(2, 0, 1).float().unsqueeze(0) / 255.0
    pixels = (pixels - MEAN) / STD
    with torch.no_grad():
        logits = frozen(pixels.cuda())
        logits = F.interpolate(logits, size=(SIZE, SIZE), mode="bilinear", align_corners=False)
    return logits[0].detach().cpu().numpy().astype(np.float32)
'''

FUSION = r'''import numpy as np
import pandas as pd
from PIL import Image

out_dir = ROOT / "artifacts/masks/final"
out_dir.mkdir(parents=True, exist_ok=True)
rows = []
for index, row in df.iterrows():
    paths = [
        Path(row.approved_mask),
        ROOT / "artifacts/masks/mask_1" / f"{row.group_id}.png",
        ROOT / "artifacts/masks/mask_2" / f"{row.group_id}.png",
        ROOT / "artifacts/masks/mask_3" / f"{row.group_id}.png",
    ]
    missing = [str(path.name) for path in paths if not path.exists()]
    assert not missing, row.group_id + " is missing " + ", ".join(missing)
    approved = Image.open(paths[0]).convert("L")
    width, height = approved.size
    votes = np.zeros((height, width), np.uint8)
    for path in paths:
        mask = np.array(Image.open(path).convert("L").resize((width, height), Image.NEAREST)) > 127
        votes += mask.astype(np.uint8)
    final = votes >= 2
    Image.fromarray((final.astype(np.uint8) * 255)).save(out_dir / f"{row.group_id}.png")
    lower = final[height // 2 :]
    rows.append({
        "group_id": row.group_id,
        "final_mask": str(out_dir / f"{row.group_id}.png"),
        "area": float(final.mean()),
        "obstruction": float(lower.mean()) if lower.size else 0.0,
    })
    done = index + 1
    if done == 1 or done % 50 == 0 or done == len(df):
        print(f"fused {done}/{len(df)}")

table = pd.DataFrame(rows)
table_path = ROOT / "artifacts/cases/final_mask.csv"
table.to_csv(table_path, index=False)
print("wrote", out_dir)
print("wrote", table_path)
print("mean area", float(table.area.mean()), "mean obstruction", float(table.obstruction.mean()))
'''


def notebook(title, intro, steps):
    cells = [{
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in (title + "\n\n" + intro).split("\n")],
    }]
    cells[0]["source"][-1] = cells[0]["source"][-1].rstrip("\n")
    for heading, code in steps:
        cells.append({
            "cell_type": "markdown",
            "metadata": {},
            "source": [heading],
        })
        source = [line + "\n" for line in code.strip("\n").split("\n")]
        source[-1] = source[-1].rstrip("\n")
        cells.append({
            "cell_type": "code",
            "metadata": {},
            "execution_count": None,
            "outputs": [],
            "source": source,
        })
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
            "accelerator": "GPU",
            "colab": {"provenance": [], "gpuType": "T4"},
        },
        "cells": cells,
    }


def write(name, title, intro, steps):
    path = OUT / name
    path.write_text(json.dumps(notebook(title, intro, steps), indent=1), encoding="utf-8")
    print("wrote", path)


write(
    "05_yolov8_mask.ipynb",
    "# 5. YOLOv8n-seg writes mask_1",
    "Run this after final_class.csv and the 484 approved masks are on Drive. "
    "The saved YOLOv8 reads the photo. A new layer reads that result, the approved mask, and the seven class scores, then writes mask_1.\n\n"
    "The approved mask is passed as a coarse location, so the new layer learns the outline from the photo. "
    "The human-approved mask is the answer. The approved PNGs are not changed.\n\n"
    "Runtime → **T4 GPU**. Run the cells from top to bottom. Wait until it prints `wrote .../mask_1`.",
    [
        ("## Step 1. Connect Google Drive", DRIVE),
        ("## Step 2. Install", "import subprocess, sys\nsubprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'ultralytics'])\nprint('Packages ready')"),
        ("## Step 3. Load the approved-mask cases", "from pathlib import Path\n" + CASES),
        ("## Step 4. Train the new layer and save mask_1", YOLO_MODEL + "\n" + TRAIN),
    ],
)
write(
    "06_segformer_mask.ipynb",
    "# 6. SegFormer-B2 writes mask_2",
    "Run this only after notebook 5 has saved `artifacts/masks/mask_1`. "
    "The saved SegFormer reads the photo. A new layer reads that result, mask_1, and the seven class scores, then writes mask_2.\n\n"
    "Runtime → **T4 GPU**. Run the cells from top to bottom. Wait until it prints `wrote .../mask_2`.",
    [
        ("## Step 1. Connect Google Drive", DRIVE),
        ("## Step 2. Install", "import subprocess, sys\nsubprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'transformers>=4.41'])\nprint('Packages ready')"),
        ("## Step 3. Load the approved-mask cases", "from pathlib import Path\n" + CASES),
        ("## Step 4. Train the new layer and save mask_2", SEGFORMER_MODEL + "\n" + TRAIN),
    ],
)
write(
    "07_deeplab_mask.ipynb",
    "# 7. DeepLabV3+ writes mask_3",
    "Run this only after notebook 6 has saved `artifacts/masks/mask_2`. "
    "The saved DeepLabV3+ reads the photo. A new layer reads that result, mask_2, and the seven class scores, then writes mask_3.\n\n"
    "Runtime → **T4 GPU**. Run the cells from top to bottom. Wait until it prints `wrote .../mask_3`.",
    [
        ("## Step 1. Connect Google Drive", DRIVE),
        ("## Step 2. Install", "import subprocess, sys\nsubprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'segmentation-models-pytorch'])\nprint('Packages ready')"),
        ("## Step 3. Load the approved-mask cases", "from pathlib import Path\n" + CASES),
        ("## Step 4. Train the new layer and save mask_3", DEEPLAB_MODEL + "\n" + TRAIN),
    ],
)
DEPTH = r'''import json
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from PIL import Image
from transformers import AutoModelForDepthEstimation

assert torch.cuda.is_available(), "Runtime -> Change runtime type -> T4 GPU, then run this cell again."
print("GPU", torch.cuda.get_device_name(0))
HF_ID = "depth-anything/Depth-Anything-V2-Small-hf"
NET = 518
model = AutoModelForDepthEstimation.from_pretrained(HF_ID).cuda().eval()
MEAN = torch.tensor([0.485, 0.456, 0.406], device="cuda").view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225], device="cuda").view(1, 3, 1, 1)

def relative_depth(image):
    small = image.resize((NET, NET), Image.BILINEAR)
    pixels = torch.from_numpy(np.array(small)).permute(2, 0, 1).float().unsqueeze(0).cuda() / 255.0
    pixels = (pixels - MEAN) / STD
    with torch.no_grad():
        pred = model(pixel_values=pixels).predicted_depth
    pred = F.interpolate(pred.unsqueeze(1), size=image.size[::-1], mode="bilinear", align_corners=False)
    depth = pred.squeeze().detach().cpu().numpy()
    return (depth - depth.min()) / (depth.max() - depth.min() + 1e-6)

rows = []
for index, row in df.iterrows():
    mask_path = ROOT / "artifacts/masks/final" / f"{row.group_id}.png"
    assert mask_path.exists(), "Run mask fusion first. Missing " + row.group_id
    image = Image.open(row.image_file).convert("RGB")
    mask = np.array(Image.open(mask_path).convert("L").resize(image.size, Image.NEAREST)) > 127
    depth = relative_depth(image)
    inside = depth[mask]
    outside = depth[~mask]
    inside_mean = float(inside.mean()) if inside.size else 0.0
    outside_mean = float(outside.mean()) if outside.size else 0.0
    rows.append({
        "group_id": row.group_id,
        "split": row.split,
        "rel_depth_inside": inside_mean,
        "rel_depth_outside": outside_mean,
        "depth_contrast": inside_mean - outside_mean,
    })
    done = index + 1
    if done == 1 or done % 25 == 0 or done == len(df):
        print(f"photos {done}/{len(df)}")

out = pd.DataFrame(rows)
out_path = ROOT / "artifacts/cases/depth_contrast.csv"
out.to_csv(out_path, index=False)
summary = {
    "model": "Depth-Anything-V2-Small",
    "n": int(len(out)),
    "note": "Relative depth on the fused final mask. Not centimetres.",
    "mean_depth_contrast": float(out.depth_contrast.mean()),
}
(ROOT / "artifacts/cases/depth_contrast_metrics.json").write_text(json.dumps(summary, indent=2))
print("wrote", out_path)
print(summary)
'''

write(
    "09_depth_anything.ipynb",
    "# 9. Depth Anything V2 writes depth_contrast",
    "Run this only after notebook 8 has saved `artifacts/masks/final`. "
    "Depth Anything V2 reads the photo and the fused final mask. "
    "It writes depth_contrast: relative depth inside the mask minus relative depth outside the mask. "
    "This is not a centimetre measurement. There is no training step.\n\n"
    "Runtime → **T4 GPU**. Run the cells from top to bottom. Wait until it prints `wrote .../depth_contrast.csv`.",
    [
        ("## Step 1. Connect Google Drive", DRIVE),
        ("## Step 2. Install", "import subprocess, sys\nsubprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'transformers>=4.41'])\nprint('Packages ready')"),
        ("## Step 3. Load the approved-mask cases", "from pathlib import Path\n" + CASES),
        ("## Step 4. Measure depth on the final mask", DEPTH),
    ],
)
URGENCY = r'''import pandas as pd

HAZARD = {
    "pothole": 1.00,
    "damaged_road": 0.90,
    "mixed_issues": 0.85,
    "broken_road_sign": 0.70,
    "illegal_parking": 0.55,
    "vandalism": 0.50,
    "littering_garbage": 0.35,
}
Q1, Q2, Q3 = 0.28435154519975187, 0.466583527152737, 0.6055087217771344

final = pd.read_csv(ROOT / "artifacts/cases/final_class.csv")
masks = pd.read_csv(ROOT / "artifacts/cases/final_mask.csv")
depth = pd.read_csv(ROOT / "artifacts/cases/depth_contrast.csv")
df = final.merge(masks, on="group_id", how="inner").merge(depth, on="group_id", how="inner")
assert len(df) > 0, "final_class.csv, final_mask.csv, and depth_contrast.csv must be in artifacts/cases."

df["hazard"] = df["final_class"].map(HAZARD)
missing = int(df["hazard"].isna().sum())
assert missing == 0, "A final_class has no hazard score."
df["impact"] = (
    0.40 * df["hazard"]
    + 0.25 * df["area"].clip(0, 1)
    + 0.20 * df["obstruction"].clip(0, 1)
    + 0.15 * df["depth_contrast"].abs().clip(0, 1)
)

def urgency_level(value):
    if value <= Q1:
        return 1
    if value <= Q2:
        return 2
    if value <= Q3:
        return 3
    return 4

df["urgency"] = df["impact"].map(urgency_level).astype(int)
df["auto_fine"] = False
keep = ["group_id", "final_class", "hazard", "area", "obstruction", "depth_contrast", "impact", "urgency", "auto_fine"]
out = df[keep].copy()
out_path = ROOT / "artifacts/cases/urgency.csv"
out.to_csv(out_path, index=False)
print("wrote", out_path)
print("rows", len(out))
print(out["urgency"].value_counts().sort_index())
'''

write(
    "10_urgency.ipynb",
    "# 10. Urgency index",
    "Run this after `depth_contrast.csv` is on Drive. No GPU is required. "
    "The notebook reads the final class, the fused mask measurements, and the new depth contrast. "
    "It writes urgency 1, 2, 3, or 4. It does not issue a parking fine.\n\n"
    "Run the cells from top to bottom. Wait until it prints `wrote .../urgency.csv`.",
    [
        ("## Step 1. Connect Google Drive", DRIVE),
        ("## Step 2. Calculate urgency", URGENCY),
    ],
)
NEEDS_PERSON = r'''import pandas as pd

urgency_path = ROOT / "artifacts/cases/urgency.csv"
final_path = ROOT / "artifacts/cases/final_class.csv"
manifest_path = ROOT / "artifacts/splits/split_manifest.csv"
assert urgency_path.exists(), "Run notebook 10 first. urgency.csv is missing."
assert final_path.exists(), "final_class.csv is missing."
assert manifest_path.exists(), "split_manifest.csv is missing."

urgency = pd.read_csv(urgency_path)
final = pd.read_csv(final_path)[["group_id", "final_class", "class_confidence"]]
manifest = pd.read_csv(manifest_path).drop_duplicates("group_id")
for column in ("usable", "readable"):
    manifest[column] = manifest[column].astype(str).str.lower().isin(["true", "1", "yes"])
quality = manifest[["group_id", "readable", "usable", "quality_tier"]]

df = urgency.drop(columns=["final_class"], errors="ignore").merge(final, on="group_id", how="left")
df = df.merge(quality, on="group_id", how="left")
assert df["final_class"].notna().all(), "A urgency row has no final class."
assert df["readable"].notna().all(), "A urgency row has no photo-quality record."

df["unsure_flag"] = df["class_confidence"].astype(float) < 0.5
df["quality_ok"] = df["readable"] & df["usable"] & (df["quality_tier"] != "unreadable")
illegal = df["final_class"].eq("illegal_parking")
quality_fail = ~df["quality_ok"]
urgency4 = df["urgency"].astype(int).eq(4)
df["needs_person"] = illegal | df["unsure_flag"] | quality_fail | urgency4
df["auto_fine"] = False

out_path = ROOT / "artifacts/cases/needs_person.csv"
keep = [
    "group_id", "final_class", "class_confidence", "unsure_flag", "quality_ok",
    "hazard", "area", "obstruction", "depth_contrast", "impact", "urgency",
    "needs_person", "auto_fine",
]
df[keep].to_csv(out_path, index=False)
print("wrote", out_path)
print("rows", len(df))
print("needs_person", int(df["needs_person"].sum()))
print("continue", int((~df["needs_person"]).sum()))
print("illegal_parking", int(illegal.sum()))
print("unsure_flag", int(df["unsure_flag"].sum()))
print("quality_fail", int(quality_fail.sum()))
print("urgency_4", int(urgency4.sum()))
'''

write(
    "11_needs_person.ipynb",
    "# 11. Update needs_person from the new urgency",
    "No GPU is required. The notebook reads `urgency.csv`, `final_class.csv`, and `split_manifest.csv` from Drive. "
    "It does not need `passed_cases.csv`.\n\n"
    "unsure_flag is true when class confidence is below 0.5. quality_ok is true when the photo is readable, usable, and not unreadable. "
    "needs_person is true when the class is illegal parking, the unsure flag is true, quality_ok is false, or urgency is 4. "
    "auto_fine stays false.\n\n"
    "Run the cells from top to bottom. Wait until it prints `wrote .../needs_person.csv`.",
    [
        ("## Step 1. Connect Google Drive", DRIVE),
        ("## Step 2. Update needs_person", NEEDS_PERSON),
    ],
)
write(
    "08_mask_fusion.ipynb",
    "# 8. Mask Fusion writes final_mask",
    "Run this only after notebooks 5, 6, and 7 have saved mask_1, mask_2, and mask_3. "
    "A pixel is kept when at least two of the four masks mark it as damage: the approved mask, mask_1, mask_2, and mask_3. "
    "The notebook then measures area and obstruction from that final mask.\n\n"
    "No GPU is required. Run the cells from top to bottom. Wait until it prints `wrote .../final_mask.csv`.",
    [
        ("## Step 1. Connect Google Drive", DRIVE),
        ("## Step 2. Load the approved-mask cases", "from pathlib import Path\n" + CASES),
        ("## Step 3. Fuse the masks and save area and obstruction", FUSION),
    ],
)

DUPLICATE = r'''import pandas as pd

cases_path = ROOT / "artifacts/cases/needs_person.csv"
pairs_path = ROOT / "artifacts/metrics/duplicate_merge_weerasinghe/duplicate_candidates.csv"
assert cases_path.exists(), "Run notebook 11 first. needs_person.csv is missing."
assert pairs_path.exists(), "duplicate_candidates.csv is missing from artifacts/metrics/duplicate_merge_weerasinghe."

cases = pd.read_csv(cases_path)
pairs = pd.read_csv(pairs_path)
pairs = pairs[pairs["same_incident_candidate"].astype(str).str.lower().isin(["true", "1", "yes"])].copy()
class_of = dict(zip(cases["group_id"].astype(str), cases["final_class"].astype(str)))
known = set(class_of)

best = {}
for row in pairs.itertuples(index=False):
    group_a = str(row.group_a)
    group_b = str(row.group_b)
    if group_a not in known or group_b not in known:
        continue
    if class_of[group_a] != class_of[group_b]:
        continue
    metres = float(row.metres)
    cosine = float(row.cosine)
    for left, right in ((group_a, group_b), (group_b, group_a)):
        current = best.get(left)
        candidate = (metres, -cosine, right)
        if current is None or candidate < current:
            best[left] = candidate

cases["case_id"] = cases["group_id"].astype(str)
cases["merge_tag"] = cases["group_id"].astype(str).map(lambda group: "" if group not in best else best[group][2])
out_path = ROOT / "artifacts/cases/duplicate_cases.csv"
cases.to_csv(out_path, index=False)
print("wrote", out_path)
print("rows", len(cases))
print("with merge_tag", int((cases["merge_tag"] != "").sum()))
print("separate cases", int((cases["merge_tag"] == "").sum()))
'''

write(
    "12_duplicate_cases.ipynb",
    "# 12. Duplicate detection writes case_id and merge_tag",
    "No GPU is required, and DINOv2 does not need to run again. "
    "The pairs were already measured: same class, within 50 metres, or visually similar and within 80 metres. "
    "Those pairs are in `artifacts/metrics/duplicate_merge_weerasinghe/duplicate_candidates.csv`.\n\n"
    "This notebook reads `needs_person.csv` and that pair list. "
    "Every case gets `case_id` equal to its `group_id`. "
    "`merge_tag` is the other case when both are in this set and they still have the same final class. "
    "A case with no match keeps `merge_tag` empty.\n\n"
    "Run the cells from top to bottom. Wait until it prints `wrote .../duplicate_cases.csv`.",
    [
        ("## Step 1. Connect Google Drive", '''from pathlib import Path
from google.colab import drive

drive.mount("/content/drive")
ROOT = Path("/content/drive/MyDrive/UrbanRepair360")
assert ROOT.exists(), "UrbanRepair360 folder was not found in My Drive."
print("Drive connected:", ROOT)
'''),
        ("## Step 2. Attach case_id and merge_tag", DUPLICATE),
    ],
)

DASHBOARD = r'''import pandas as pd

cases_path = ROOT / "artifacts/cases/duplicate_cases.csv"
manifest_path = ROOT / "artifacts/splits/split_manifest.csv"
assert cases_path.exists(), "Run notebook 12 first. duplicate_cases.csv is missing."
assert manifest_path.exists(), "split_manifest.csv is missing."

cases = pd.read_csv(cases_path)
manifest = pd.read_csv(manifest_path).drop_duplicates("group_id")
photo = manifest[["group_id", "processed_path", "gps_lat", "gps_lon"]]
df = cases.merge(photo, on="group_id", how="left")
assert df["processed_path"].notna().all(), "A case has no photo path."

df["safe_photo"] = df["processed_path"].map(lambda path: str(ROOT / path))
df["final_mask"] = df["group_id"].astype(str).map(
    lambda group: str(ROOT / "artifacts/masks/final" / f"{group}.png")
)
missing = [path for path in df["final_mask"] if not Path(path).exists()]
assert not missing, "Missing final mask " + Path(missing[0]).name

needs_person = df["needs_person"].astype(str).str.lower().isin(["true", "1", "yes"])
df["needs_person"] = needs_person
df["auto_fine"] = False
df["redacted"] = False
df["dashboard_status"] = needs_person.map(lambda flag: "Needs a person" if flag else "Queued")
df["dashboard_ready"] = True

keep = [
    "case_id", "group_id", "merge_tag", "dashboard_status", "needs_person", "auto_fine",
    "final_class", "class_confidence", "urgency", "impact", "hazard",
    "area", "obstruction", "depth_contrast", "quality_ok", "unsure_flag",
    "safe_photo", "final_mask", "redacted", "gps_lat", "gps_lon", "dashboard_ready",
]
out = df[keep].copy()
out_path = ROOT / "artifacts/cases/dashboard_cases.csv"
out.to_csv(out_path, index=False)
print("wrote", out_path)
print("rows", len(out))
print(out["dashboard_status"].value_counts())
'''

write(
    "13_dashboard_cases.ipynb",
    "# 13. Officer dashboard record",
    "No GPU is required. This is the last stage. "
    "It reads `duplicate_cases.csv` and writes `dashboard_cases.csv` for the officer.\n\n"
    "Each row keeps the photo, final class, final mask, urgency, needs_person, case_id, and merge_tag. "
    "A case that needs a person is marked Needs a person. The others start as Queued. "
    "Repairing and Done are left for an officer to set later. auto_fine stays false. "
    "The photo is the cleaned project photo. This step does not blur faces or number plates.\n\n"
    "Run the cells from top to bottom. Wait until it prints `wrote .../dashboard_cases.csv`.",
    [
        ("## Step 1. Connect Google Drive", '''from pathlib import Path
from google.colab import drive

drive.mount("/content/drive")
ROOT = Path("/content/drive/MyDrive/UrbanRepair360")
assert ROOT.exists(), "UrbanRepair360 folder was not found in My Drive."
print("Drive connected:", ROOT)
'''),
        ("## Step 2. Write the officer case record", DASHBOARD),
    ],
)
