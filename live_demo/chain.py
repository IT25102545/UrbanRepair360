"""One new photo through the trained class chain, SAM 3, depth, urgency, and the fee."""

from __future__ import annotations

import gc
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import transforms
from transformers import AutoImageProcessor, AutoModelForDepthEstimation, AutoModelForImageClassification

ROOT = Path(__file__).resolve().parents[1]
CLASS_ORDER = (
    "littering_garbage",
    "vandalism",
    "broken_road_sign",
    "damaged_road",
    "illegal_parking",
    "mixed_issues",
    "pothole",
)
PROMPTS = {
    "littering_garbage": "garbage",
    "vandalism": "graffiti",
    "broken_road_sign": "road sign",
    "damaged_road": "damaged road",
    "illegal_parking": "parked car",
    "mixed_issues": "road damage",
    "pothole": "pothole",
}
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
FEE_BASE = {1: 500, 2: 1500, 3: 3000, 4: 6000}
CHECKPOINTS = {
    "convnext": ROOT / "artifacts/metrics/clf_fonseka/best.pt",
    "dinov2": ROOT / "artifacts/metrics/clf_weerasinghe/best.pt",
    "siglip": ROOT / "artifacts/metrics/clf_wimalasiri/best.pt",
    "vit": ROOT / "artifacts/metrics/clf_herath/best.pt",
}
HEADS = {
    "dinov2": ROOT / "artifacts/cases/class_probs_2.pt",
    "siglip": ROOT / "artifacts/cases/class_probs_3.pt",
    "vit": ROOT / "artifacts/cases/vit_passed_probs.pt",
}
LOCAL_MODELS = {
    "convnext": ROOT / "live_demo" / "weights" / "convnext",
    "dinov2": ROOT / "live_demo" / "weights" / "dinov2",
    "siglip": ROOT / "live_demo" / "weights" / "siglip",
    "vit": ROOT / "live_demo" / "weights" / "vit",
}
DEPTH_LOCAL = ROOT / "live_demo" / "weights" / "depth"

DINO_ENCODE = transforms.Compose([
    transforms.Resize(256, interpolation=transforms.InterpolationMode.BICUBIC),
    transforms.CenterCrop(224),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])
SIGLIP_ENCODE = transforms.Compose([
    transforms.Resize((224, 224), interpolation=transforms.InterpolationMode.BICUBIC),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5]),
])
VIT_ENCODE = transforms.Compose([
    transforms.Resize((224, 224), interpolation=transforms.InterpolationMode.BILINEAR),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5]),
])
CONV_FALLBACK = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


def _scores(prob) -> dict[str, float]:
    return {name: float(prob[index]) for index, name in enumerate(CLASS_ORDER)}


def _vector(scores: dict[str, float]) -> torch.Tensor:
    return torch.tensor([[scores[name] for name in CLASS_ORDER]], dtype=torch.float32)


def _rename(state, model):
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
    missing = [key for key in sorted(needed - incoming) if "classifier" not in key]
    if missing:
        raise RuntimeError("Checkpoint does not match. First missing key: " + missing[0])
    return renamed


def _weights_ready() -> bool:
    return (ROOT / "live_demo" / "weights" / "READY").exists()


def _model_source(kind: str, hf_id: str) -> str:
    local = LOCAL_MODELS[kind]
    if _weights_ready() and (local / "model.safetensors").exists():
        return str(local)
    return hf_id


def _load_classifier(path: Path, kind: str):
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    model = AutoModelForImageClassification.from_pretrained(
        _model_source(kind, ckpt["hf_id"]),
        num_labels=len(ckpt["label2id"]),
        ignore_mismatched_sizes=True,
    )
    model.load_state_dict(_rename(ckpt["model"], model), strict=False)
    model.eval()
    for parameter in model.parameters():
        parameter.requires_grad = False
    return model, ckpt


def _free(*objects) -> None:
    for item in objects:
        del item
    gc.collect()


def _convnext_pixels(image: Image.Image, hf_id: str) -> torch.Tensor:
    try:
        try:
            processor = AutoImageProcessor.from_pretrained(hf_id, use_fast=False)
        except TypeError:
            processor = AutoImageProcessor.from_pretrained(hf_id)
        return processor(images=[image], return_tensors="pt")["pixel_values"]
    except Exception:
        return CONV_FALLBACK(image).unsqueeze(0)


def _convnext(image: Image.Image) -> dict[str, float]:
    model, ckpt = _load_classifier(CHECKPOINTS["convnext"], "convnext")
    pixels = _convnext_pixels(image, ckpt["hf_id"])
    with torch.no_grad():
        prob = torch.softmax(model(pixel_values=pixels).logits, dim=-1)[0]
    id2label = {int(index): name for name, index in ckpt["label2id"].items()}
    scores = {id2label[index]: float(prob[index]) for index in range(len(prob))}
    _free(model, ckpt, pixels, prob)
    return {name: scores[name] for name in CLASS_ORDER}


def _features(kind: str, model, pixels: torch.Tensor) -> torch.Tensor:
    with torch.no_grad():
        if kind == "dinov2":
            backbone = model.dinov2 if hasattr(model, "dinov2") else model.base_model
            return backbone(pixel_values=pixels).last_hidden_state[:, 0]
        if kind == "vit":
            return model.vit(pixel_values=pixels).last_hidden_state[:, 0]
        vision = getattr(model, "vision_model", None)
        if vision is None and hasattr(model, "siglip"):
            vision = model.siglip.vision_model
        out = vision(pixel_values=pixels)
        if out.pooler_output is not None:
            return out.pooler_output
        return out.last_hidden_state[:, 0]


def _pass_head(kind: str, image: Image.Image, previous: dict[str, float]) -> dict[str, float]:
    encode = {"dinov2": DINO_ENCODE, "siglip": SIGLIP_ENCODE, "vit": VIT_ENCODE}[kind]
    model, _ckpt = _load_classifier(CHECKPOINTS[kind], kind)
    pixels = encode(image).unsqueeze(0)
    feats = _features(kind, model, pixels)
    saved = torch.load(HEADS[kind], map_location="cpu", weights_only=False)
    head = torch.nn.Linear(int(saved["image_dim"]) + 7, 7)
    head.load_state_dict(saved["head"])
    head.eval()
    if feats.shape[-1] != int(saved["image_dim"]):
        raise RuntimeError(kind + " features are " + str(feats.shape[-1]) + ", head expects " + str(saved["image_dim"]))
    with torch.no_grad():
        prob = torch.softmax(head(torch.cat([feats, _vector(previous)], dim=1)), dim=-1)[0]
    scores = _scores(prob)
    _free(model, feats, pixels, head, saved, prob)
    return scores


def _largest_mask(results, size) -> np.ndarray:
    width, height = size
    best = None
    best_count = 0
    for result in results or []:
        masks = getattr(result, "masks", None)
        if masks is None or getattr(masks, "data", None) is None:
            continue
        data = masks.data.detach().cpu().numpy()
        for mask in data:
            count = int((mask > 0.5).sum())
            if count > best_count:
                best = mask
                best_count = count
    if best is None:
        return np.zeros((height, width), dtype=np.uint8)
    image = Image.fromarray((best > 0.5).astype(np.uint8) * 255)
    return np.array(image.resize((width, height), Image.NEAREST))


def _sam3(image_path: Path, class_name: str, size) -> np.ndarray:
    from ultralytics.models.sam import SAM3SemanticPredictor

    weights = None
    for candidate in (
        ROOT / "live_demo" / "sam3.pt",
        ROOT / "artifacts" / "models" / "sam3.pt",
        ROOT / "sam3.pt",
    ):
        if candidate.exists():
            weights = candidate
            break
    if weights is None:
        raise FileNotFoundError(
            "SAM 3 weights are not on this PC. Download sam3.pt from Hugging Face after access is approved, "
            "and save it as live_demo/sam3.pt."
        )
    predictor = SAM3SemanticPredictor(overrides={
        "conf": 0.25,
        "task": "segment",
        "mode": "predict",
        "model": str(weights),
        "device": "cpu",
        "save": False,
        "verbose": False,
    })
    predictor.set_image(str(image_path))
    results = predictor(text=[PROMPTS[class_name]])
    mask = _largest_mask(results, size)
    _free(predictor, results)
    return mask


def _depth(image: Image.Image, mask: np.ndarray) -> float:
    depth_id = str(DEPTH_LOCAL) if _weights_ready() and (DEPTH_LOCAL / "model.safetensors").exists() else "depth-anything/Depth-Anything-V2-Small-hf"
    model = AutoModelForDepthEstimation.from_pretrained(depth_id).eval()
    net = 518
    small = image.resize((net, net), Image.BILINEAR)
    pixels = torch.from_numpy(np.array(small)).permute(2, 0, 1).float().unsqueeze(0) / 255.0
    mean = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
    pixels = (pixels - mean) / std
    with torch.no_grad():
        pred = model(pixel_values=pixels).predicted_depth
    pred = F.interpolate(pred.unsqueeze(1), size=image.size[::-1], mode="bilinear", align_corners=False)
    depth = pred.squeeze().detach().cpu().numpy()
    depth = (depth - depth.min()) / (depth.max() - depth.min() + 1e-6)
    inside = mask > 127
    in_values = depth[inside]
    out_values = depth[~inside]
    contrast = 0.0
    if in_values.size and out_values.size:
        contrast = float(in_values.mean() - out_values.mean())
    _free(model, pixels, pred, depth)
    return contrast


def _urgency(impact: float) -> int:
    if impact <= Q1:
        return 1
    if impact <= Q2:
        return 2
    if impact <= Q3:
        return 3
    return 4


def run_case(image_path: Path, on_stage=None) -> dict:
    torch.set_num_threads(4)
    image = Image.open(image_path).convert("RGB")
    image.thumbnail((1024, 1024))
    image.save(image_path, quality=90)

    def stage(name: str) -> None:
        if on_stage:
            on_stage(name)

    stage("ConvNeXt")
    probs_1 = _convnext(image)
    stage("DINOv2")
    probs_2 = _pass_head("dinov2", image, probs_1)
    stage("SigLIP")
    probs_3 = _pass_head("siglip", image, probs_2)
    stage("ViT")
    final_scores = _pass_head("vit", image, probs_3)
    final_class = max(CLASS_ORDER, key=lambda name: final_scores[name])
    confidence = final_scores[final_class]
    hazard = HAZARD[final_class]

    stage("SAM 3")
    sam_note = ""
    try:
        mask = _sam3(image_path, final_class, image.size)
    except Exception as exc:
        mask = np.zeros((image.size[1], image.size[0]), dtype=np.uint8)
        sam_note = str(exc)
    mask_path = image_path.with_name(image_path.stem + "_mask.png")
    Image.fromarray(mask).save(mask_path)
    area = float((mask > 127).mean())
    height = mask.shape[0]
    lower = mask[height // 2 :, :]
    obstruction = float((lower > 127).mean()) if lower.size else 0.0

    stage("Depth")
    depth_contrast = _depth(image, mask)
    impact = (
        0.40 * hazard
        + 0.25 * min(max(area, 0.0), 1.0)
        + 0.20 * min(max(obstruction, 0.0), 1.0)
        + 0.15 * min(abs(depth_contrast), 1.0)
    )
    urgency = _urgency(impact)
    if final_class == "illegal_parking":
        fee = int(round(FEE_BASE[urgency] * (1.0 + obstruction)))
    else:
        fee = 0

    return {
        "final_class": final_class,
        "class_confidence": round(confidence, 4),
        "class_probs": {name: round(final_scores[name], 4) for name in CLASS_ORDER},
        "hazard": hazard,
        "area": round(area, 4),
        "obstruction": round(obstruction, 4),
        "depth_contrast": round(depth_contrast, 4),
        "impact": round(impact, 4),
        "urgency": urgency,
        "fee": fee,
        "auto_fine": fee > 0,
        "needs_person": False,
        "mask": mask_path.name,
        "prompt": PROMPTS[final_class],
        "sam_note": sam_note,
    }
