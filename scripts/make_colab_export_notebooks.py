"""Build step-by-step Colab notebooks for trained value passing."""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(r"d:\PROJECTS\AIML NEW\notebooks\colab_export")

DRIVE = r'''
import time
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

INSTALL = r'''
import subprocess, sys
subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "transformers>=4.41", "scikit-learn"])
print("Packages ready")
'''

SPLIT = r'''
import pandas as pd

CLASS_ORDER = [
    "littering_garbage", "vandalism", "broken_road_sign", "damaged_road",
    "illegal_parking", "mixed_issues", "pothole",
]
label2id = {name: i for i, name in enumerate(CLASS_ORDER)}

manifest = pd.read_csv(ROOT / "artifacts/splits/split_manifest.csv")
for column in ("eval_primary", "usable"):
    manifest[column] = manifest[column].astype(str).str.lower().isin(["true", "1", "yes"])
primary = manifest[manifest["eval_primary"] & manifest["usable"]].copy()
train_df = primary[primary["split"] == "train"].reset_index(drop=True)
val_df = primary[primary["split"] == "val"].reset_index(drop=True)
test_df = primary[primary["split"] == "test"].reset_index(drop=True)
print("train", len(train_df), "val", len(val_df), "test", len(test_df), "all", len(primary))
'''

CONV_SCORE = r'''
import torch
from PIL import Image
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from transformers import AutoImageProcessor, AutoModelForImageClassification

def rename_checkpoint(state, model):
    """Older checkpoints use query/key/value names. Current Colab uses q_proj/k_proj/v_proj."""
    renamed = {}
    for key, value in state.items():
        new_key = key
        new_key = new_key.replace(".attention.attention.query.", ".attention.q_proj.")
        new_key = new_key.replace(".attention.attention.key.", ".attention.k_proj.")
        new_key = new_key.replace(".attention.attention.value.", ".attention.v_proj.")
        new_key = new_key.replace(".attention.output.dense.", ".attention.o_proj.")
        renamed[new_key] = value
    incoming = set(renamed)
    needed = set(model.state_dict())
    still_missing = [key for key in sorted(needed - incoming) if "classifier" not in key]
    if still_missing:
        raise RuntimeError("Checkpoint still does not match. First missing key: " + still_missing[0])
    return renamed

CKPT = "artifacts/metrics/clf_fonseka/best.pt"
assert (ROOT / CKPT).exists(), "ConvNeXt best.pt not found"
ckpt = torch.load(ROOT / CKPT, map_location="cpu", weights_only=False)
id2label = {int(v): k for k, v in ckpt["label2id"].items()}

try:
    processor = AutoImageProcessor.from_pretrained(ckpt["hf_id"], use_fast=False)
except TypeError:
    processor = AutoImageProcessor.from_pretrained(ckpt["hf_id"])
fallback = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])
model = AutoModelForImageClassification.from_pretrained(
    ckpt["hf_id"], num_labels=len(ckpt["label2id"]), ignore_mismatched_sizes=True,
)
model.load_state_dict(rename_checkpoint(ckpt["model"], model), strict=False)
model.cuda().eval()

class PhotoSet(Dataset):
    def __init__(self, frame):
        self.frame = frame
    def __len__(self):
        return len(self.frame)
    def __getitem__(self, i):
        row = self.frame.iloc[i]
        image = Image.open(ROOT / row.processed_path).convert("RGB")
        try:
            pixel = processor(images=[image], return_tensors="pt")["pixel_values"].squeeze(0)
        except Exception:
            pixel = fallback(image)
        return row.group_id, pixel

def collate(batch):
    ids = [item[0] for item in batch]
    pixels = torch.stack([item[1] for item in batch])
    return ids, pixels

loader = DataLoader(PhotoSet(primary), batch_size=16, shuffle=False, num_workers=0, collate_fn=collate)
rows = []
done = 0
for ids, pixels in loader:
    with torch.no_grad():
        probs = torch.softmax(model(pixel_values=pixels.cuda()).logits, dim=-1).cpu()
    for group_id, prob in zip(ids, probs):
        record = {"group_id": group_id}
        for index, score in enumerate(prob.tolist()):
            record[id2label[index]] = score
        rows.append(record)
    done += len(ids)
    print(f"{done}/{len(primary)}")

out = pd.DataFrame(rows)[["group_id", *CLASS_ORDER]]
dest = ROOT / "artifacts/cases/class_probs_1.csv"
dest.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(dest, index=False)
print("Saved", dest, "rows", len(out))
'''

TRAIN = r'''
import torch
import torch.nn.functional as F
from PIL import Image
from sklearn.metrics import f1_score
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from transformers import AutoModelForImageClassification

def rename_checkpoint(state, model):
    """Older checkpoints use query/key/value names. Current Colab uses q_proj/k_proj/v_proj."""
    renamed = {}
    for key, value in state.items():
        new_key = key
        new_key = new_key.replace(".attention.attention.query.", ".attention.q_proj.")
        new_key = new_key.replace(".attention.attention.key.", ".attention.k_proj.")
        new_key = new_key.replace(".attention.attention.value.", ".attention.v_proj.")
        new_key = new_key.replace(".attention.output.dense.", ".attention.o_proj.")
        renamed[new_key] = value
    incoming = set(renamed)
    needed = set(model.state_dict())
    still_missing = [key for key in sorted(needed - incoming) if "classifier" not in key]
    if still_missing:
        raise RuntimeError("Checkpoint still does not match. First missing key: " + still_missing[0])
    return renamed

CKPT = "__CKPT__"
PREV = "__PREV__"
OUT_CSV = "__OUT__"
assert (ROOT / CKPT).exists(), "Checkpoint not found: " + CKPT
assert (ROOT / PREV).exists(), "Run the previous notebook first. Missing " + PREV

prev = pd.read_csv(ROOT / PREV).set_index("group_id")
missing = [gid for gid in primary["group_id"] if gid not in prev.index]
assert not missing, "Previous scores missing for " + missing[0]

ckpt = torch.load(ROOT / CKPT, map_location="cpu", weights_only=False)
base = AutoModelForImageClassification.from_pretrained(
    ckpt["hf_id"], num_labels=len(ckpt["label2id"]), ignore_mismatched_sizes=True,
)
base.load_state_dict(rename_checkpoint(ckpt["model"], base), strict=False)
base.cuda().eval()
for parameter in base.parameters():
    parameter.requires_grad = False

encode = __ENCODE__

def image_features(pixel_values):
    __FEATURES__

old_layer = base.classifier
if not isinstance(old_layer, torch.nn.Linear):
    old_layer = [layer for layer in old_layer.modules() if isinstance(layer, torch.nn.Linear)][-1]
probe = image_features(encode(Image.open(ROOT / primary.iloc[0].processed_path).convert("RGB")).unsqueeze(0).cuda())
image_dim = probe.shape[-1]
head = torch.nn.Linear(image_dim + 7, 7).cuda()
with torch.no_grad():
    if old_layer.weight.shape[1] == image_dim:
        head.weight[:, :image_dim].copy_(old_layer.weight)
        head.bias.copy_(old_layer.bias)
    head.weight[:, image_dim:].zero_()
print("New layer reads photo features plus 7 previous scores")
print("Reading each photo once. Later epochs reuse these features.")

class PhotoSet(Dataset):
    def __init__(self, frame):
        self.frame = frame.reset_index(drop=True)
    def __len__(self):
        return len(self.frame)
    def __getitem__(self, i):
        row = self.frame.iloc[i]
        image = Image.open(ROOT / row.processed_path).convert("RGB")
        return row.group_id, encode(image)

def collate(batch):
    ids = [item[0] for item in batch]
    pixels = torch.stack([item[1] for item in batch])
    return ids, pixels

photo_loader = DataLoader(PhotoSet(primary), batch_size=32, shuffle=False, num_workers=0, collate_fn=collate)
cached = {}
done = 0
for ids, pixels in photo_loader:
    feats = image_features(pixels.cuda()).cpu()
    for group_id, feat in zip(ids, feats):
        cached[group_id] = feat
    done += len(ids)
    print(f"photos {done}/{len(primary)}")

def pack(frame):
    feats = torch.stack([cached[gid] for gid in frame["group_id"]])
    scores = torch.tensor(prev.loc[frame["group_id"], CLASS_ORDER].astype("float32").to_numpy())
    labels = torch.tensor([label2id[str(name)] for name in frame["class_slug"]])
    weights = torch.tensor(frame["train_sample_weight"].astype("float32").to_numpy())
    return feats, scores, labels, weights

train_x, train_s, train_y, train_w = pack(train_df)
val_x, val_s, val_y, _val_w = pack(val_df)
test_x, test_s, test_y, _test_w = pack(test_df)
all_x, all_s, _all_y, _all_w = pack(primary)
opt = torch.optim.AdamW(head.parameters(), lr=1e-3)

def predict(feats, scores):
    head.eval()
    with torch.no_grad():
        logits = head(torch.cat([feats.cuda(), scores.cuda()], dim=1))
    return logits.argmax(dim=1).cpu()

best_f1, best_state = -1.0, None
for epoch in range(1, 4):
    head.train()
    order = torch.randperm(len(train_x))
    for start in range(0, len(order), 256):
        choice = order[start:start + 256]
        logits = head(torch.cat([train_x[choice].cuda(), train_s[choice].cuda()], dim=1))
        loss = (F.cross_entropy(logits, train_y[choice].cuda(), reduction="none") * train_w[choice].cuda()).mean()
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
    score = f1_score(val_y.tolist(), predict(val_x, val_s).tolist(), average="macro", zero_division=0)
    print("epoch", epoch, "val macro-F1", round(float(score), 4))
    if score > best_f1:
        best_f1 = score
        best_state = {key: value.detach().cpu().clone() for key, value in head.state_dict().items()}

head.load_state_dict(best_state)
head.eval()
print("Best val macro-F1", round(float(best_f1), 4))
test_score = f1_score(test_y.tolist(), predict(test_x, test_s).tolist(), average="macro", zero_division=0)
print("Test macro-F1", round(float(test_score), 4))

with torch.no_grad():
    probs = torch.softmax(head(torch.cat([all_x.cuda(), all_s.cuda()], dim=1)), dim=-1).cpu()
save_rows = []
for group_id, prob in zip(primary["group_id"], probs):
    record = {"group_id": group_id}
    for name, score in zip(CLASS_ORDER, prob.tolist()):
        record[name] = score
    save_rows.append(record)

out = pd.DataFrame(save_rows)[["group_id", *CLASS_ORDER]]
dest = ROOT / OUT_CSV
dest.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(dest, index=False)
torch.save({"head": best_state, "image_dim": image_dim}, ROOT / OUT_CSV.replace(".csv", ".pt"))
print("Saved", dest, "rows", len(out))
'''

DINO_ENCODE = r'''transforms.Compose([
    transforms.Resize(256, interpolation=transforms.InterpolationMode.BICUBIC),
    transforms.CenterCrop(224),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])'''

SIGLIP_ENCODE = r'''transforms.Compose([
    transforms.Resize((224, 224), interpolation=transforms.InterpolationMode.BICUBIC),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5]),
])'''

VIT_ENCODE = r'''transforms.Compose([
    transforms.Resize((224, 224), interpolation=transforms.InterpolationMode.BILINEAR),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5]),
])'''

DINO_FEATS = r'''
    backbone = base.dinov2 if hasattr(base, "dinov2") else base.base_model
    with torch.no_grad():
        return backbone(pixel_values=pixel_values).last_hidden_state[:, 0]
'''

VIT_FEATS = r'''
    with torch.no_grad():
        return base.vit(pixel_values=pixel_values).last_hidden_state[:, 0]
'''

SIGLIP_FEATS = r'''
    vision = getattr(base, "vision_model", None)
    if vision is None and hasattr(base, "siglip"):
        vision = base.siglip.vision_model
    with torch.no_grad():
        out = vision(pixel_values=pixel_values)
    if out.pooler_output is not None:
        return out.pooler_output
    return out.last_hidden_state[:, 0]
'''

FINAL = r'''
final = out.copy()
final["final_class"] = final[CLASS_ORDER].idxmax(axis=1)
final["class_confidence"] = final[CLASS_ORDER].max(axis=1)
final_path = ROOT / "artifacts/cases/final_class.csv"
final[["group_id", "final_class", "class_confidence", *CLASS_ORDER]].to_csv(final_path, index=False)
print("Saved", final_path)
'''


def lines(text: str) -> list[str]:
    parts = text.strip("\n").splitlines()
    if not parts:
        return []
    return [line + "\n" for line in parts[:-1]] + [parts[-1]]


def md(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": lines(text)}


def code(text: str) -> dict:
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": lines(text)}


def notebook(title: str, about: str, cells: list[dict]) -> dict:
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
            "accelerator": "GPU",
            "colab": {"provenance": [], "gpuType": "T4"},
        },
        "cells": [md(f"# {title}\n\n{about}\n\nRuntime → **T4 GPU**. Run the cells from top to bottom."), *cells],
    }


def train_code(ckpt: str, prev: str, out_csv: str, encode: str, features: str) -> str:
    return (
        TRAIN.replace("__CKPT__", ckpt)
        .replace("__PREV__", prev)
        .replace("__OUT__", out_csv)
        .replace("__ENCODE__", encode.strip())
        .replace("__FEATURES__", features.strip())
    )


def write(name: str, payload: dict) -> None:
    path = OUT / name
    path.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    json.loads(path.read_text(encoding="utf-8"))
    print(name)


def main() -> None:
    write("01_export_convnext_probs.ipynb", notebook(
        "1. ConvNeXt writes class_probs_1",
        "ConvNeXt stays as already trained. This notebook reads each photo and saves `class_probs_1.csv` for the full official split. It does not train.",
        [
            md("## Step 1. Connect Google Drive"),
            code(DRIVE),
            md("## Step 2. Install packages"),
            code(INSTALL),
            md("## Step 3. Load the official split"),
            code(SPLIT),
            md("## Step 4. Score every photo and save class_probs_1.csv"),
            code(CONV_SCORE),
        ],
    ))
    write("02_export_dinov2_probs.ipynb", notebook(
        "2. DINOv2 learns from the photo and class_probs_1",
        "Run this only after notebook 1 has saved `class_probs_1.csv`. DINOv2 reads the photo and those scores, trains a new layer on both, and saves `class_probs_2.csv`.",
        [
            md("## Step 1. Connect Google Drive"),
            code(DRIVE),
            md("## Step 2. Install packages"),
            code(INSTALL),
            md("## Step 3. Load the official split"),
            code(SPLIT),
            md("## Step 4. Train on the photo plus class_probs_1, then save class_probs_2.csv"),
            code(train_code(
                "artifacts/metrics/clf_weerasinghe/best.pt",
                "artifacts/cases/class_probs_1.csv",
                "artifacts/cases/class_probs_2.csv",
                DINO_ENCODE,
                DINO_FEATS,
            )),
        ],
    ))
    write("03_export_siglip_probs.ipynb", notebook(
        "3. SigLIP learns from the photo and class_probs_2",
        "Run this only after notebook 2 has saved `class_probs_2.csv`. SigLIP reads the photo and those scores, trains a new layer on both, and saves `class_probs_3.csv`.",
        [
            md("## Step 1. Connect Google Drive"),
            code(DRIVE),
            md("## Step 2. Install packages"),
            code(INSTALL),
            md("## Step 3. Load the official split"),
            code(SPLIT),
            md("## Step 4. Train on the photo plus class_probs_2, then save class_probs_3.csv"),
            code(train_code(
                "artifacts/metrics/clf_wimalasiri/best.pt",
                "artifacts/cases/class_probs_2.csv",
                "artifacts/cases/class_probs_3.csv",
                SIGLIP_ENCODE,
                SIGLIP_FEATS,
            )),
        ],
    ))
    vit = train_code(
        "artifacts/metrics/clf_herath/best.pt",
        "artifacts/cases/class_probs_3.csv",
        "artifacts/cases/vit_passed_probs.csv",
        VIT_ENCODE,
        VIT_FEATS,
    )
    write("04_export_vit_probs.ipynb", notebook(
        "4. ViT learns from the photo and class_probs_3",
        "Run this only after notebook 3 has saved `class_probs_3.csv`. ViT reads the photo and those scores, trains a new layer on both, and saves `final_class.csv`. The printed test macro-F1 is the new system score.",
        [
            md("## Step 1. Connect Google Drive"),
            code(DRIVE),
            md("## Step 2. Install packages"),
            code(INSTALL),
            md("## Step 3. Load the official split"),
            code(SPLIT),
            md("## Step 4. Train on the photo plus class_probs_3, then save final_class.csv"),
            code(vit + "\n" + FINAL),
        ],
    ))


if __name__ == "__main__":
    main()
