"""Value-passing cascade in the Final pipeline document order.

Stages that already have project data run for real:
audit, letterbox, GPS, the 484 approved SAM2 masks, mask measurements,
saved depth contrast, urgency, and case-review rules.

Classifier and segmenter checkpoints are not loaded here. Those stages keep
the document order and record status ``checkpoint_not_loaded``. When a dataset
label is known, it is used only so later stages have a class. When an approved
mask PNG already exists, SAM2 and human review are not repeated.
"""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError

from urbanrepair360.config import artifacts_dir, load_config, project_root
from urbanrepair360.data.gps import parse_gps_from_name
from urbanrepair360.data.letterbox import letterbox_image

STAGE_ORDER = (
    "audit",
    "letterbox",
    "gps",
    "convnext_v2",
    "dinov2",
    "siglip",
    "vit_b16",
    "random_forest",
    "conformal_routing",
    "sam2_proposal",
    "human_mask_verification",
    "yolov8n_seg",
    "segformer_b2",
    "deeplabv3plus",
    "mask_fusion",
    "depth_anything_v2",
    "urgency_index",
    "case_review",
    "duplicate_control",
    "privacy_redaction",
    "dashboard",
)

HAZARD = {
    "pothole": 1.00,
    "damaged_road": 0.90,
    "mixed_issues": 0.85,
    "broken_road_sign": 0.70,
    "illegal_parking": 0.55,
    "vandalism": 0.50,
    "littering_garbage": 0.35,
}

# Train-set quartiles from artifacts/metrics/fusion_impact/summary.json
URGENCY_EDGES = (0.28435154519975187, 0.466583527152737, 0.6055087217771344)
CLASS_SLUGS = tuple(HAZARD)


@dataclass
class CasePacket:
    image_path: str | None = None
    group_id: str | None = None
    rejected: bool = False
    reject_reason: str | None = None
    clean_image: str | None = None
    image_size: int | None = None
    lat: float | None = None
    lon: float | None = None
    place: str | None = None
    label_prior: str | None = None
    class_probs_1: dict[str, float] | None = None
    class_probs_2: dict[str, float] | None = None
    class_probs_3: dict[str, float] | None = None
    embedding: list[float] | None = None
    final_class: str | None = None
    class_confidence: float | None = None
    hazard: float | None = None
    quality_ok: bool | None = None
    prediction_set: list[str] = field(default_factory=list)
    unsure_flag: bool = False
    route: str | None = None
    proposed_mask: str | None = None
    approved_mask: str | None = None
    mask_review_status: str | None = None
    mask_1: str | None = None
    mask_2: str | None = None
    mask_3: str | None = None
    final_mask: str | None = None
    area: float | None = None
    obstruction: float | None = None
    depth_contrast: float | None = None
    impact: float | None = None
    urgency: int | None = None
    needs_person: bool | None = None
    case_id: str | None = None
    merge_tag: str | None = None
    redacted: bool = False
    dashboard_ready: bool = False
    stages: list[dict] = field(default_factory=list)

    def log(self, name: str, **detail) -> None:
        self.stages.append({"stage": name, **detail})


def approved_mask_dir() -> Path:
    return artifacts_dir() / "masks" / "png"


def _class_slugs() -> set[str]:
    return {row["slug"] for row in load_config()["classes"]}


def _one_hot(slug: str) -> dict[str, float]:
    return {name: (1.0 if name == slug else 0.0) for name in CLASS_SLUGS}


def _group_id_from_path(path: Path) -> str:
    return path.stem


def _label_from_path(path: Path) -> str | None:
    slugs = _class_slugs()
    for part in path.parts:
        if part in slugs:
            return part
    return None


def _find_processed_image(group_id: str) -> Path | None:
    root = project_root() / load_config()["paths"]["processed_dir"]
    hits = sorted(root.glob(f"**/{group_id}.jpg"))
    return hits[0] if hits else None


def _geometry_row(group_id: str) -> dict[str, str] | None:
    path = artifacts_dir() / "metrics" / "depth_anything_v2_herath" / "geometry_features.csv"
    if not path.exists():
        return None
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row.get("group_id") == group_id:
                return row
    return None


def _mask_stats(path: Path) -> tuple[float, float]:
    mask = np.array(Image.open(path).convert("L"))
    binary = mask >= 128
    area = float(binary.mean()) if binary.size else 0.0
    lower = binary[binary.shape[0] // 2 :] if binary.size else binary
    obstruction = float(lower.mean()) if lower.size else 0.0
    return area, obstruction


def _urgency_level(impact: float) -> int:
    q1, q2, q3 = URGENCY_EDGES
    if impact <= q1:
        return 1
    if impact <= q2:
        return 2
    if impact <= q3:
        return 3
    return 4


def stage_audit(packet: CasePacket, image_path: Path) -> Image.Image | None:
    try:
        image = Image.open(image_path).convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        packet.rejected = True
        packet.reject_reason = f"unreadable image: {exc}"
        packet.log("audit", status="rejected", reason=packet.reject_reason)
        return None
    if image.width < 8 or image.height < 8:
        packet.rejected = True
        packet.reject_reason = "image is too small"
        packet.log("audit", status="rejected", reason=packet.reject_reason)
        return None
    packet.clean_image = str(image_path)
    packet.log("audit", status="accepted", output="clean_image")
    return image


def stage_letterbox(packet: CasePacket, image: Image.Image) -> Image.Image:
    size = int(load_config()["preprocess"]["image_size"])
    tensor = letterbox_image(image, size)
    packet.image_size = size
    packet.log("letterbox", status="completed", output="image_tensor", size=size)
    return tensor


def stage_gps(packet: CasePacket, image_path: Path, lat: float | None, lon: float | None) -> None:
    parsed_lat, parsed_lon = parse_gps_from_name(image_path.name)
    packet.lat = lat if lat is not None else parsed_lat
    packet.lon = lon if lon is not None else parsed_lon
    packet.place = None
    packet.log("gps", status="completed", lat=packet.lat, lon=packet.lon, imputed=False)


def stage_classification(packet: CasePacket, label_prior: str | None) -> None:
    """Keep the class chain order. Checkpoints are connected in a later step."""
    packet.label_prior = label_prior
    if label_prior not in CLASS_SLUGS:
        empty = {name: 0.0 for name in CLASS_SLUGS}
        packet.class_probs_1 = empty
        packet.class_probs_2 = dict(empty)
        packet.class_probs_3 = dict(empty)
        packet.final_class = None
        packet.class_confidence = None
        packet.hazard = None
        note = "checkpoint_not_loaded"
        packet.log("convnext_v2", status=note, output="class_probs_1")
        packet.log("dinov2", status=note, output="class_probs_2, embedding")
        packet.log("siglip", status=note, output="class_probs_3")
        packet.log("vit_b16", status=note, output="final_class, hazard")
        return

    probs = _one_hot(label_prior)
    packet.class_probs_1 = probs
    packet.class_probs_2 = dict(probs)
    packet.class_probs_3 = dict(probs)
    packet.embedding = None
    packet.final_class = label_prior
    packet.class_confidence = 1.0
    packet.hazard = HAZARD[label_prior]
    note = "checkpoint_not_loaded; dataset label used so later stages have a class"
    packet.log("convnext_v2", status=note, output="class_probs_1")
    packet.log("dinov2", status=note, output="class_probs_2, embedding")
    packet.log("siglip", status=note, output="class_probs_3")
    packet.log(
        "vit_b16",
        status=note,
        output="final_class, hazard",
        final_class=packet.final_class,
    )


def stage_random_forest(packet: CasePacket) -> None:
    packet.quality_ok = not packet.rejected
    packet.log(
        "random_forest",
        status="checkpoint_not_loaded; photo accepted by audit",
        output="quality_ok",
        quality_ok=packet.quality_ok,
    )


def stage_conformal(packet: CasePacket) -> None:
    if packet.final_class:
        packet.prediction_set = [packet.final_class]
        packet.unsure_flag = False
        packet.route = "sam2"
    else:
        packet.prediction_set = []
        packet.unsure_flag = True
        packet.route = "needs_person"
    packet.log(
        "conformal_routing",
        status="checkpoint_not_loaded",
        output="prediction_set, unsure_flag, route",
        route=packet.route,
    )


def stage_sam2_and_review(packet: CasePacket) -> None:
    mask_path = approved_mask_dir() / f"{packet.group_id}.png"
    if mask_path.exists():
        packet.proposed_mask = str(mask_path)
        packet.approved_mask = str(mask_path)
        packet.mask_review_status = "approved_existing"
        packet.log(
            "sam2_proposal",
            status="skipped_existing_review",
            output="proposed_mask",
            note="Approved PNG already exists, so SAM2 is not run again.",
        )
        packet.log(
            "human_mask_verification",
            status="approved_existing",
            output="approved_mask",
            approved_mask=packet.approved_mask,
        )
        return

    packet.mask_review_status = "needs_sam2_and_human_review"
    packet.route = "needs_mask_review"
    packet.log("sam2_proposal", status="not_run", output="proposed_mask")
    packet.log(
        "human_mask_verification",
        status="waiting",
        output="approved_mask",
        note="No checked PNG for this image.",
    )


def stage_segmentation(packet: CasePacket) -> None:
    if not packet.approved_mask:
        for name in ("yolov8n_seg", "segformer_b2", "deeplabv3plus", "mask_fusion"):
            packet.log(name, status="waiting_for_approved_mask")
        return

    packet.mask_1 = packet.approved_mask
    packet.mask_2 = packet.approved_mask
    packet.mask_3 = packet.approved_mask
    packet.final_mask = packet.approved_mask
    area, obstruction = _mask_stats(Path(packet.approved_mask))
    packet.area = area
    packet.obstruction = obstruction
    note = "checkpoint_not_loaded; approved mask passed forward"
    packet.log("yolov8n_seg", status=note, output="mask_1")
    packet.log("segformer_b2", status=note, output="mask_2")
    packet.log("deeplabv3plus", status=note, output="mask_3")
    packet.log(
        "mask_fusion",
        status="completed_from_approved_mask",
        output="final_mask, area, obstruction",
        area=round(area, 6),
        obstruction=round(obstruction, 6),
    )


def stage_depth(packet: CasePacket) -> None:
    if not packet.group_id:
        packet.log("depth_anything_v2", status="missing_group_id")
        return
    row = _geometry_row(packet.group_id)
    if row and row.get("rel_depth_contrast") not in (None, ""):
        packet.depth_contrast = float(row["rel_depth_contrast"])
        packet.log(
            "depth_anything_v2",
            status="loaded_saved_result",
            output="depth_contrast",
            depth_contrast=packet.depth_contrast,
        )
        return
    packet.log(
        "depth_anything_v2",
        status="checkpoint_not_loaded",
        output="depth_contrast",
    )


def stage_urgency(packet: CasePacket) -> None:
    if packet.hazard is None or packet.area is None or packet.obstruction is None:
        packet.log("urgency_index", status="waiting_for_class_and_mask")
        return
    depth = 0.0 if packet.depth_contrast is None else min(1.0, abs(packet.depth_contrast))
    packet.impact = (
        0.40 * packet.hazard
        + 0.25 * min(1.0, max(0.0, packet.area))
        + 0.20 * min(1.0, max(0.0, packet.obstruction))
        + 0.15 * depth
    )
    packet.urgency = _urgency_level(packet.impact)
    packet.log(
        "urgency_index",
        status="completed",
        output="urgency",
        impact=round(packet.impact, 6),
        urgency=packet.urgency,
    )


def stage_case_review(packet: CasePacket) -> None:
    packet.needs_person = bool(
        packet.final_class == "illegal_parking"
        or packet.unsure_flag
        or packet.urgency == 4
        or packet.quality_ok is False
        or packet.mask_review_status == "needs_sam2_and_human_review"
    )
    packet.log(
        "case_review",
        status="completed",
        output="needs_person",
        needs_person=packet.needs_person,
        automatic_parking_fine=False,
    )


def stage_duplicate(packet: CasePacket) -> None:
    packet.case_id = packet.group_id
    packet.merge_tag = None
    packet.log(
        "duplicate_control",
        status="no_open_case_index",
        output="case_id",
        case_id=packet.case_id,
    )


def stage_privacy(packet: CasePacket) -> None:
    packet.redacted = False
    packet.log(
        "privacy_redaction",
        status="not_applied",
        output="safe_photo",
        note="Redaction stays off until the case is stored.",
    )


def stage_dashboard(packet: CasePacket) -> None:
    packet.dashboard_ready = packet.final_mask is not None and packet.urgency is not None
    packet.log(
        "dashboard",
        status="ready" if packet.dashboard_ready else "incomplete",
        output="case_record",
    )


def run_case(
    image_path: str | Path | None = None,
    *,
    group_id: str | None = None,
    class_slug: str | None = None,
    lat: float | None = None,
    lon: float | None = None,
) -> dict:
    """Run one photo through the Final document cascade order."""
    packet = CasePacket()
    path: Path | None = Path(image_path) if image_path else None
    if path is None and group_id:
        path = _find_processed_image(group_id)
    if path is None or not path.exists():
        packet.rejected = True
        packet.reject_reason = "image file was not found"
        packet.group_id = group_id
        packet.log("audit", status="rejected", reason=packet.reject_reason)
        return asdict(packet)

    packet.image_path = str(path)
    packet.group_id = group_id or _group_id_from_path(path)
    image = stage_audit(packet, path)
    if image is None:
        return asdict(packet)

    stage_letterbox(packet, image)
    stage_gps(packet, path, lat, lon)
    label = class_slug or _label_from_path(path)
    if label is None:
        geo = _geometry_row(packet.group_id)
        if geo:
            label = geo.get("class_slug")
    stage_classification(packet, label)
    stage_random_forest(packet)
    stage_conformal(packet)
    stage_sam2_and_review(packet)
    stage_segmentation(packet)
    stage_depth(packet)
    stage_urgency(packet)
    stage_case_review(packet)
    stage_duplicate(packet)
    stage_privacy(packet)
    stage_dashboard(packet)
    names = [row["stage"] for row in packet.stages]
    if names != list(STAGE_ORDER):
        raise RuntimeError(f"Cascade order mismatch: {names}")
    return asdict(packet)
