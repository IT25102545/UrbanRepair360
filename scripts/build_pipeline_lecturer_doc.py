"""Build a detailed lecturer pipeline document with per-model explanations and embedded flow diagram."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

OUT_REPORTS = Path(r"d:\PROJECTS\AIML NEW\reports\UrbanRepair360_Pipeline_Design_for_Lecturer.docx")
OUT_DOWNLOADS = Path(r"c:\Users\User\Downloads\UrbanRepair360_Pipeline_Lecturer_FULL.docx")
FLOW_CANDIDATES = [
    Path(r"C:\Users\User\.cursor\projects\d-PROJECTS-AIML-NEW\assets\UrbanRepair360_Pipeline_Flow_Lecturer.jpg"),
    Path(r"C:\Users\User\.cursor\projects\d-PROJECTS-AIML-NEW\assets\UrbanRepair360_Pipeline_Flow_Lecturer.png"),
    Path(r"c:\Users\User\Downloads\UrbanRepair360_Pipeline_Flow_Lecturer.jpg"),
    Path(r"c:\Users\User\Downloads\UrbanRepair360_Pipeline_Flow_Lecturer.png"),
]


def font(run, size=11, bold=False, italic=False):
    run.font.name = "Calibri"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic


def p(doc, text, size=11, bold=False, italic=False, center=False, after=6):
    para = doc.add_paragraph()
    if center:
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run(text)
    font(run, size=size, bold=bold, italic=italic)
    para.paragraph_format.space_after = Pt(after)
    return para


def bullets(doc, items):
    for item in items:
        para = doc.add_paragraph(item, style="List Bullet")
        for run in para.runs:
            font(run, size=11)


def table(doc, headers, rows):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(h)
        font(run, size=10, bold=True)
    for r_i, row in enumerate(rows, start=1):
        for c_i, val in enumerate(row):
            cell = t.rows[r_i].cells[c_i]
            cell.text = ""
            run = cell.paragraphs[0].add_run(str(val))
            font(run, size=10)
    doc.add_paragraph()


def model_block(doc, title, member, task, what_list, why_list, vin, vout, passes_to, checks=None, note=None):
    doc.add_heading(title, level=3)
    p(doc, f"Member: {member}", bold=True)
    p(doc, f"Task type: {task}", bold=True)
    if checks:
        p(doc, "What the model looks for in the photo", bold=True)
        bullets(doc, checks)
    p(doc, "What this model does", bold=True)
    if isinstance(what_list, str):
        p(doc, what_list)
    else:
        bullets(doc, what_list)
    p(doc, "Why it is used in this position", bold=True)
    if isinstance(why_list, str):
        p(doc, why_list)
    else:
        bullets(doc, why_list)
    p(doc, "Input values received", bold=True)
    p(doc, vin)
    p(doc, "Output values produced", bold=True)
    p(doc, vout)
    p(doc, "Values passed to the next stage", bold=True)
    p(doc, passes_to)
    if note:
        p(doc, f"Note: {note}", italic=True)


def main():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(0.75)
    sec.bottom_margin = Inches(0.75)
    sec.left_margin = Inches(0.85)
    sec.right_margin = Inches(0.85)

    # Cover
    p(doc, "Sri Lanka Institute of Information Technology", 14, bold=True, center=True)
    p(doc, "Faculty of Computing", 11, center=True)
    p(doc, "IT2011 – Artificial Intelligence and Machine Learning", 11, center=True)
    p(doc, "Year 2, Semester 1 – 2026", 11, center=True)
    p(doc, "", 11, center=True)
    p(doc, "UrbanRepair360", 22, bold=True, center=True)
    p(
        doc,
        "Detailed System Pipeline Design for Lecturer Review",
        13,
        bold=True,
        center=True,
    )
    p(
        doc,
        "Value-Passing Architecture: Classification → Masking → Geometry → Urgency → Officer Dashboard",
        11,
        center=True,
    )
    p(doc, "Group 23", 12, bold=True, center=True)

    table(
        doc,
        ["Member", "ID", "Classification contribution", "Masking / system contribution"],
        [
            ["Samarakoon M. S. A. D. (Leader)", "IT25102545", "Random Forest quality gate", "Mask Fusion, Urgency, Dashboard"],
            ["Fonseka D. V. A. N.", "IT25102546", "ConvNeXt V2", "DeepLabV3+"],
            ["Weerasinghe R. A.", "IT25102547", "DINOv2 (+ embedding)", "YOLOv8n-seg, Duplicate rule"],
            ["Wimalasiri K. T. M.", "IT25102543", "SigLIP", "SegFormer-B2, Letterbox, Conformal"],
            ["Herath H. M. S. N.", "IT25102548", "ViT-B/16", "SAM2 cleanup, Depth Anything V2"],
        ],
    )

    # 1
    doc.add_heading("1. Purpose of this document", level=1)
    p(
        doc,
        "This document explains the UrbanRepair360 advanced pipeline in detail for lecturer review. "
        "It describes every major model, what that model does, which values it receives, which values it produces, "
        "and which values are passed to the next stage.",
    )
    p(doc, "Two complementary activities are distinguished clearly:", bold=True)
    bullets(
        doc,
        [
            "Research comparison: models were evaluated independently on one frozen grouped split using locked metrics.",
            "System pipeline design: selected models are arranged so outputs move forward and improve the final municipal case.",
        ],
    )
    p(
        doc,
        "Comparison answers which model is strong. The pipeline answers how models work together.",
        italic=True,
    )

    # 2
    doc.add_heading("2. System objective", level=1)
    p(
        doc,
        "UrbanRepair360 converts one street photograph into an auditable repair case for municipal decision support. "
        "The system does not stop at a class label. It also estimates damage location, relative geometry, urgency, "
        "uncertainty handling, duplicate status and officer-facing case status.",
    )
    p(doc, "Seven target classes:")
    bullets(
        doc,
        [
            "littering_garbage",
            "vandalism",
            "broken_road_sign",
            "damaged_road",
            "illegal_parking",
            "mixed_issues",
            "pothole",
        ],
    )

    # 3 flow diagram
    doc.add_heading("3. Pipeline flow diagram", level=1)
    p(
        doc,
        "Figure 1 shows the complete value-passing order. Preparation comes first, then the classification chain, "
        "then the masking chain, then geometry/urgency/review/operations.",
    )
    flow = next((c for c in FLOW_CANDIDATES if c.exists()), None)
    if flow:
        doc.add_picture(str(flow), width=Inches(6.3))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = cap.add_run("Figure 1. UrbanRepair360 value-passing pipeline flow.")
        font(run, size=10, italic=True)
    else:
        p(doc, "[Flow diagram image will be inserted here]", italic=True)

    p(doc, "Compact textual flow:", bold=True)
    p(
        doc,
        "Audit → Letterbox → GPS → ConvNeXt → DINOv2 → SigLIP → ViT → Random Forest → "
        "Conformal/Router → YOLO-seg → SegFormer → DeepLabV3+ → SAM2 → Mask Fusion → "
        "Depth Anything → Urgency → Review → Duplicate → Redact → Dashboard",
        italic=True,
    )

    # 4 model inventory
    doc.add_heading("4. Model inventory by task", level=1)
    doc.add_heading("4.1 Classification models", level=2)
    p(doc, "Classification answers: What municipal issue is present in the photograph?")
    table(
        doc,
        ["Order", "Model", "Member", "Main output", "Research anchor"],
        [
            ["1", "ConvNeXt V2", "Fonseka", "class_probs_1", "Deep CNN classifier"],
            ["2", "DINOv2", "Weerasinghe", "class_probs_2 + embedding", "Self-supervised features"],
            ["3", "SigLIP", "Wimalasiri", "class_probs_3", "Test macro-F1 0.825"],
            ["4", "ViT-B/16", "Herath", "final_class + hazard", "Best test macro-F1 0.858"],
            ["5", "Random Forest", "Samarakoon", "quality_ok", "Classical trust/quality gate"],
        ],
    )

    doc.add_heading("4.2 Segmentation / masking models", level=2)
    p(
        doc,
        "In this project, segmentation and masking mean the same practical task: locate damage pixels and produce a damage region mask "
        "(damage versus background).",
    )
    table(
        doc,
        ["Order", "Model", "Member", "Main output", "Research anchor"],
        [
            ["1", "YOLOv8n-seg", "Weerasinghe", "mask_1_coarse", "Fast coarse localization"],
            ["2", "SegFormer-B2", "Wimalasiri", "mask_2_refined", "Strong validation damage IoU"],
            ["3", "DeepLabV3+", "Fonseka", "mask_3_strong", "Best test damage IoU 0.581 / mIoU 0.691"],
            ["4", "SAM2 cleanup", "Herath", "mask_4_clean", "Boundary refinement"],
            ["5", "Mask Fusion", "Samarakoon", "final_mask + area + obstruction", "Official mask + measurements"],
        ],
    )
    p(
        doc,
        "SegMAN was planned as a primary segmenter in the research design but was not trained; no SegMAN score is claimed.",
        italic=True,
    )

    # 5 detailed preparation
    doc.add_heading("5. Block A – Preparation stages", level=1)
    doc.add_heading("5.1 Stage 0 – Audit filter", level=2)
    p(doc, "What happens: The system rejects unusable photographs before any model runs.")
    p(doc, "Why: Blank, mosaic, or destroyed frames would corrupt both classification and masking.")
    p(doc, "Input: raw photograph")
    p(doc, "Output passed forward: clean_image")

    doc.add_heading("5.2 Stage 1 – Letterbox preprocessing (Wimalasiri)", level=2)
    p(doc, "What happens: The clean image is placed into a fixed square canvas with padding and without stretching.")
    p(doc, "Why: Stretching can distort cracks and holes and create false visual cues.")
    p(doc, "Input: clean_image")
    p(doc, "Output passed forward: image_tensor")

    doc.add_heading("5.3 Stage 2 – GPS capture (parallel)", level=2)
    p(doc, "What happens: Latitude and longitude are read from the capture device when available.")
    p(doc, "Why: Location is required for map display and duplicate detection. Missing GPS is not invented by mean imputation.")
    p(doc, "Input: device location services / available metadata")
    p(doc, "Output stored for later: lat, lon, place")

    # 6 classification details
    doc.add_heading("6. Block B – Classification chain (detailed model-by-model)", level=1)
    p(
        doc,
        "In the classification chain, models pass class-probability values forward. "
        "Each model improves the current belief about the issue type. "
        "The chain ends with one final class decision.",
    )

    p(doc, "What class_probs means", bold=True)
    p(
        doc,
        "Each classifier measures a probability score for every municipal class. "
        "Example: pothole 0.55, damaged_road 0.25, littering_garbage 0.10, vandalism 0.05, "
        "broken_road_sign 0.03, illegal_parking 0.01, mixed_issues 0.01. "
        "These seven scores are called class_probs and usually sum to 1. "
        "Later classifiers do not ignore the previous result; they update those scores using new visual evidence.",
    )
    p(
        doc,
        "In simple terms: class_probs = how sure the model is about each problem type.",
        italic=True,
    )

    model_block(
        doc,
        "6.1 ConvNeXt V2 – first deep classifier",
        "Fonseka",
        "Classification",
        [
            "Reads the full prepared image using a modern convolutional network.",
            "Checks local visual evidence such as asphalt texture, crack patterns, litter appearance, paint marks, sign edges and vehicle cues.",
            "Converts that visual evidence into seven class scores (class probabilities).",
            "Produces the first deep hypothesis of the issue type before any later refinement.",
        ],
        [
            "CNNs are strong at early local-texture reading, so ConvNeXt is a good first stage.",
            "Later models should not start from zero; they should improve an existing probability vector.",
            "This position creates class_probs_1 as a prior for DINOv2.",
            "Fonseka owns ConvNeXt in the group contribution structure.",
        ],
        "image_tensor",
        "class_probs_1 = seven class probabilities (for example pothole 0.48, damaged_road 0.21, ...)",
        "Passes class_probs_1 to DINOv2.",
        checks=[
            "Road surface texture (smooth, cracked, broken)",
            "Hole-like dark depressions versus flat damage",
            "Garbage / object clutter patterns",
            "Sign board shapes and edges",
            "Vehicle presence cues related to parking scenes",
        ],
    )

    model_block(
        doc,
        "6.2 DINOv2 – refined classifier and embedding generator",
        "Weerasinghe",
        "Classification + representation",
        [
            "Re-reads the image with self-supervised visual features.",
            "Receives ConvNeXt’s class_probs_1 and updates the seven class scores to class_probs_2.",
            "Builds an embedding vector (image fingerprint) that summarizes the whole scene.",
            "Keeps both a better class belief and a reusable similarity code for later duplicate checks.",
        ],
        [
            "DINOv2 is strong when labels are limited because it transfers general visual features well.",
            "It is placed second so it can correct or stabilize ConvNeXt’s first guess.",
            "This is also the natural place to extract an embedding once, then reuse it later for duplicates.",
            "Weerasinghe owns DINOv2 and the duplicate stage, so embedding creation belongs here.",
        ],
        "image_tensor + class_probs_1",
        "class_probs_2 (updated seven-class probabilities) + embedding (fingerprint vector)",
        "Passes class_probs_2 to SigLIP. Stores embedding for the later duplicate stage.",
        checks=[
            "Global scene similarity patterns",
            "Repeated visual structure useful for near-duplicate cases",
            "Whether ConvNeXt’s first class belief should be increased or reduced",
            "Stable features that survive lighting and small viewpoint changes",
        ],
    )

    model_block(
        doc,
        "6.3 SigLIP – vision-language class refinement",
        "Wimalasiri",
        "Classification",
        [
            "Reads the image together with class meaning linked to language concepts.",
            "Compares visual evidence with municipal class ideas such as “pothole”, “garbage”, “broken road sign”.",
            "Updates the current probability vector from class_probs_2 to class_probs_3.",
            "Reduces confusion when two classes look partly similar but mean different municipal actions.",
        ],
        [
            "Municipal classes are word-like categories, so a vision-language model is useful before the final decision.",
            "It is placed after DINOv2 so semantic class meaning can refine a strong visual prior.",
            "It is placed before ViT so the final classifier receives a semantically cleaned probability vector.",
            "In frozen-split comparison, SigLIP reached test macro-F1 0.825, so it is a strong mid-chain refiner.",
        ],
        "image_tensor + class_probs_2",
        "class_probs_3 (semantically refined seven-class probabilities)",
        "Passes class_probs_3 to ViT-B/16.",
        checks=[
            "Whether the scene matches the language meaning of each class",
            "Confusion between damaged road versus pothole",
            "Confusion between litter versus mixed issues",
            "Sign-related cues linked to “broken road sign”",
        ],
    )

    model_block(
        doc,
        "6.4 ViT-B/16 – final class authority",
        "Herath",
        "Classification",
        [
            "Reads the whole image with a transformer classifier that attends to global context.",
            "Uses the refined probability vector class_probs_3 as supporting prior information.",
            "Measures final confidence and selects one official class label.",
            "Also outputs hazard, the class-based risk prior used later by urgency.",
        ],
        [
            "ViT achieved the best test macro-F1 (0.858), so it is the final class authority.",
            "Transformers are strong at combining global scene context, which is useful after earlier local/semantic refinement.",
            "The pipeline must lock one final_class before masking and urgency begin.",
            "Herath owns ViT, so final classification responsibility is placed here.",
        ],
        "image_tensor + class_probs_3",
        "final_class + class_confidence + hazard",
        "Passes final_class and hazard to Random Forest, router, masking route and urgency formula.",
        checks=[
            "Whole-scene layout, not only one local patch",
            "Whether earlier probability peaks are consistent with global context",
            "Final confidence of the chosen class",
            "Class-to-hazard mapping for later urgency",
        ],
    )

    model_block(
        doc,
        "6.5 Random Forest – quality and trust gate",
        "Samarakoon",
        "Classical quality gate (classification support)",
        [
            "Does not replace ViT’s class label.",
            "Checks classical image-quality features such as blur, darkness and other reliability cues.",
            "Combines those features with the chosen class to decide whether the case is trustworthy.",
            "Outputs a simple trust flag: quality_ok true or false.",
        ],
        [
            "Deep classifiers can still be confident on weak photos.",
            "A classical gate is easy to explain and useful just before routing.",
            "This protects later masking and urgency from low-trust inputs.",
            "Samarakoon owns feature/quality work and the operational trust path.",
        ],
        "quality features + final_class",
        "quality_ok (true/false)",
        "Passes quality_ok to router and human-review logic.",
        checks=[
            "Blur / sharpness (for example Laplacian-style cues)",
            "Darkness or over-exposure",
            "Whether the photo looks too poor for automatic trust",
            "Consistency between quality state and chosen class",
        ],
    )

    doc.add_heading("6.6 Conformal prediction and router", level=3)
    p(doc, "Member / lead: Wimalasiri for conformal study; router is system control logic.", bold=True)
    p(doc, "What conformal does", bold=True)
    bullets(
        doc,
        [
            "Reads classifier scores from the classification chain.",
            "Builds a prediction set of plausible classes, not only one forced label.",
            "Measures whether the model is sure enough for automatic trust.",
            "Outputs unsure_flag when human review should be considered.",
        ],
    )
    p(doc, "Why it is used in this position", bold=True)
    bullets(
        doc,
        [
            "Uncertainty must be checked after class scores exist and before masking/urgency commit the case path.",
            "It is a safety layer, not a replacement for ViT.",
            "It supports Needs a person when class belief is unstable.",
        ],
    )
    p(doc, "Input: classifier scores from the classification chain")
    p(doc, "Output: prediction_set + unsure_flag")
    p(doc, "What the router does", bold=True)
    bullets(
        doc,
        [
            "Uses final_class, quality_ok and unsure_flag to choose the next path.",
            "Illegal parking, low quality or uncertainty seed Needs a person.",
            "Damage-like classes continue into the masking chain.",
            "Evidence is retained even when human review is required.",
        ],
    )
    p(
        doc,
        "Honesty note: In the completed conformal experiment, calibration was studied with ConvNeXt and often produced singleton sets. "
        "Therefore policy-based review remains necessary.",
        italic=True,
    )
    p(doc, "Values passed forward: route decision + needs_person seed + final_class into the masking block.")

    # 7 masking details
    doc.add_heading("7. Block C – Segmentation / masking chain (detailed model-by-model)", level=1)
    p(
        doc,
        "After the issue type is known, masking models locate the damaged region. "
        "Each model receives the previous mask estimate and improves localization. "
        "The block ends with one official final mask and numeric mask measurements.",
    )

    p(
        doc,
        "Mask meaning: a mask is a pixel map that marks damaged area versus background. "
        "Each masking model improves that map. The final mask is then measured for area and obstruction.",
        italic=True,
    )

    model_block(
        doc,
        "7.1 YOLOv8n-seg – coarse mask",
        "Weerasinghe",
        "Segmentation / masking",
        [
            "Scans the image for the damaged region after the class is known.",
            "Draws the first coarse damage mask quickly.",
            "Marks approximate damage pixels versus background.",
            "Provides a starting spatial hypothesis for later refinement models.",
        ],
        [
            "A fast first mask is needed before slower refinement models run.",
            "Placed first in the masking chain because YOLO is efficient for coarse localization.",
            "final_class is used as a route/prior: masking runs when the issue is damage-like.",
            "Weerasinghe owns YOLO-seg, so the first mask stage belongs here.",
        ],
        "image_tensor + final_class",
        "mask_1_coarse (first damage region map)",
        "Passes mask_1_coarse to SegFormer-B2.",
        checks=[
            "Rough damaged region location in the frame",
            "Whether a visible damage blob exists to mask",
            "Coarse object/region boundaries suitable for later refinement",
            "Fast localization rather than perfect edges",
        ],
    )

    model_block(
        doc,
        "7.2 SegFormer-B2 – refined mask",
        "Wimalasiri",
        "Segmentation / masking",
        [
            "Receives YOLO’s coarse mask and re-segments the scene with a transformer encoder.",
            "Improves region consistency and shape of the damage area.",
            "Reduces obvious coarse errors from the first mask proposal.",
            "Outputs a cleaner refined mask for the next strong segmenter.",
        ],
        [
            "Transformer segmenters are strong on scene structure, so SegFormer is a good refinement stage.",
            "It is placed after YOLO so refinement starts from an existing spatial proposal instead of from nothing.",
            "In experiments SegFormer showed strong validation damage IoU.",
            "Wimalasiri owns SegFormer-B2, so this refinement role is assigned here.",
        ],
        "image_tensor + mask_1_coarse",
        "mask_2_refined (improved damage region map)",
        "Passes mask_2_refined to DeepLabV3+.",
        checks=[
            "Scene-level structure of road and damage",
            "Whether coarse mask regions should grow, shrink or split",
            "More consistent damage/background separation",
            "Medium-scale shape refinement before the strongest mask model",
        ],
    )

    model_block(
        doc,
        "7.3 DeepLabV3+ – strong mask",
        "Fonseka",
        "Segmentation / masking",
        [
            "Performs strong semantic segmentation on the image using the refined mask context.",
            "Predicts a high-quality damage-versus-background map.",
            "Improves the mask that will later drive area, obstruction and depth gating.",
            "Acts as the main high-accuracy mask stage in the chain.",
        ],
        [
            "DeepLabV3+ achieved the best tested damage IoU (0.581) and mIoU (0.691) on the masked test subset.",
            "It is placed after SegFormer so the strongest tested segmenter works on an already refined proposal.",
            "Urgency quality depends on mask quality, so the strongest mask model must appear before fusion.",
            "Fonseka owns DeepLabV3+, so the strong-mask role is placed here.",
        ],
        "image_tensor + mask_2_refined",
        "mask_3_strong (high-quality damage mask)",
        "Passes mask_3_strong to SAM2 cleanup.",
        checks=[
            "Fine semantic damage regions on asphalt/road context",
            "Better separation of damaged pixels from background",
            "Mask quality suitable for area measurement",
            "Strong localization before boundary cleanup",
        ],
    )

    model_block(
        doc,
        "7.4 SAM2 – boundary cleanup",
        "Herath",
        "Segmentation / masking refinement",
        [
            "Receives the strong DeepLab mask and cleans its edges.",
            "Removes noisy border pixels and sharpens the damage outline.",
            "Produces a cleaner boundary mask for official fusion.",
            "Improves geometry measurement stability.",
        ],
        [
            "Even a strong mask can have rough borders that distort area/obstruction.",
            "SAM2 is suited to boundary-focused cleanup after semantic segmentation.",
            "Cleanup is placed immediately before fusion so Mask Fusion receives cleaner candidates.",
            "Herath owns SAM2-style mask cleanup in this pipeline design.",
        ],
        "image_tensor + mask_3_strong",
        "mask_4_clean (boundary-cleaned mask)",
        "Passes mask_4_clean to Mask Fusion.",
        checks=[
            "Edge noise around the damage region",
            "Whether border pixels belong to damage or background",
            "Contour smoothness useful for stable area measurement",
            "Final cleanup before official mask selection",
        ],
    )

    model_block(
        doc,
        "7.5 Mask Fusion – final official mask",
        "Samarakoon",
        "Segmentation / masking fusion",
        [
            "Receives all mask proposals from the masking chain.",
            "Fuses/validates them into one official final_mask.",
            "Measures area = how large the damage region is.",
            "Measures obstruction = how much lower-road area is affected/blocked.",
        ],
        [
            "Later stages cannot use four different masks; they need one official mask.",
            "Urgency needs numeric area and obstruction, so measurement belongs here.",
            "Fusion is an operational ownership stage for Samarakoon after member segmenters finish.",
            "This converts masking outputs into decision-ready geometry features.",
        ],
        "mask_1_coarse + mask_2_refined + mask_3_strong + mask_4_clean",
        "final_mask + area + obstruction",
        "Passes final_mask, area and obstruction to Depth and Urgency.",
        checks=[
            "Agreement / disagreement among mask proposals",
            "Which mask candidate should become official",
            "Damage size relative to the image",
            "Lower-half obstruction relevant to road use",
        ],
    )

    # 8 decision
    doc.add_heading("8. Block D – Geometry, urgency, review and operations", level=1)

    model_block(
        doc,
        "8.1 Depth Anything V2 – mask-gated relative depth",
        "Herath",
        "Geometry estimation",
        [
            "Estimates relative depth from the photograph.",
            "Uses only pixels inside final_mask (mask-gated).",
            "Summarizes how different the damaged region looks in relative depth.",
            "Outputs depth_contrast for urgency, not centimetre depth.",
        ],
        [
            "Severity should use geometry inside the damage region, not the whole photo.",
            "Depth is placed after Mask Fusion because it depends on the official mask.",
            "Only relative depth is scientifically safe without camera calibration.",
            "Herath owns Depth Anything V2, so geometry scoring is placed here.",
        ],
        "image_tensor + final_mask",
        "depth_contrast (relative severity cue)",
        "Passes depth_contrast to the urgency formula.",
        checks=[
            "Relative near/far structure inside the masked damage region",
            "Whether the damaged area shows stronger depth contrast than surroundings",
            "Geometry cue useful for urgency, not metric reconstruction",
        ],
        note="No centimetre pothole depth is claimed without camera calibration.",
    )

    doc.add_heading("8.2 Urgency formula – Samarakoon", level=3)
    p(doc, "Task type: Decision fusion", bold=True)
    p(doc, "What this module does", bold=True)
    bullets(
        doc,
        [
            "Receives class hazard from ViT and geometry values from Mask Fusion and Depth.",
            "Combines them with fixed transparent weights.",
            "Maps the combined score into urgency levels 1 to 4.",
            "Produces a priority value officers can understand immediately.",
        ],
    )
    p(doc, "Why it is used in this position", bold=True)
    bullets(
        doc,
        [
            "Urgency must come after class and mask/depth are available.",
            "A formula is explainable for viva and municipal review.",
            "It converts model outputs into an operational priority signal.",
        ],
    )
    p(doc, "Inputs received: hazard + area + obstruction + depth_contrast")
    p(doc, "Outputs produced: urgency ∈ {1,2,3,4}")
    p(doc, "Fixed weights:")
    bullets(
        doc,
        [
            "Hazard (from final class): 0.40",
            "Area (from final mask): 0.25",
            "Obstruction (from final mask): 0.20",
            "Relative depth contrast: 0.15",
        ],
    )
    p(doc, "Values passed forward: urgency is passed to the review stage and dashboard case packet.")

    doc.add_heading("8.3 Human-review update", level=3)
    p(
        doc,
        "What it does: Finalizes Needs a person when automatic hard action would be unsafe or ethically inappropriate.",
    )
    p(doc, "Inputs: final_class, unsure_flag, urgency, quality_ok")
    p(doc, "Output: needs_person")
    p(doc, "Triggered when any of the following is true:")
    bullets(
        doc,
        [
            "Class is illegal parking",
            "Conformal result is unsure",
            "Urgency equals 4",
            "Quality gate failed",
        ],
    )
    p(doc, "Ethics rule: no automatic parking fines.", bold=True)

    doc.add_heading("8.4 Duplicate detection – Weerasinghe", level=3)
    p(
        doc,
        "What it does: Determines whether the new report is likely the same open incident.",
    )
    p(doc, "Inputs received from earlier stages: final_class + lat/lon + DINOv2 embedding")
    p(doc, "Output: case_id or merge_tag")
    p(
        doc,
        "Why this order is correct: duplicate checking needs the final class, location and visual fingerprint. "
        "Those values are all available only after classification/GPS/embedding stages.",
    )

    doc.add_heading("8.5 Privacy redaction and dashboard", level=3)
    p(
        doc,
        "Redaction occurs after machine-learning inference and before storage/sharing, producing safe_photo. "
        "Early irreversible redaction is avoided because it can remove evidence needed by classifiers and maskers.",
    )
    p(
        doc,
        "The dashboard receives the full case packet: final_class, confidence, prediction_set, final_mask summary, "
        "area, obstruction, depth_contrast, urgency, needs_person, duplicate status, GPS/place, safe_photo and status fields.",
    )

    # 9 handoff table
    doc.add_heading("9. Complete value-passing table", level=1)
    table(
        doc,
        ["Stage", "Model / module", "Receives", "Produces", "Passes to"],
        [
            ["0", "Audit", "raw photo", "clean_image", "Letterbox"],
            ["1", "Letterbox", "clean_image", "image_tensor", "All ML models"],
            ["2", "GPS", "device location", "lat, lon, place", "Duplicate + dashboard"],
            ["3", "ConvNeXt", "image_tensor", "class_probs_1", "DINOv2"],
            ["4", "DINOv2", "image_tensor, class_probs_1", "class_probs_2, embedding", "SigLIP; later Duplicate"],
            ["5", "SigLIP", "image_tensor, class_probs_2", "class_probs_3", "ViT"],
            ["6", "ViT-B/16", "image_tensor, class_probs_3", "final_class, hazard", "RF, Router, Masking, Urgency"],
            ["7", "Random Forest", "features, final_class", "quality_ok", "Router / Review"],
            ["8", "Conformal + Router", "scores, class, quality_ok", "unsure_flag, path", "Masking / Review"],
            ["9", "YOLOv8n-seg", "image_tensor, final_class", "mask_1_coarse", "SegFormer"],
            ["10", "SegFormer-B2", "image_tensor, mask_1", "mask_2_refined", "DeepLabV3+"],
            ["11", "DeepLabV3+", "image_tensor, mask_2", "mask_3_strong", "SAM2"],
            ["12", "SAM2", "image_tensor, mask_3", "mask_4_clean", "Mask Fusion"],
            ["13", "Mask Fusion", "all masks", "final_mask, area, obstruction", "Depth, Urgency"],
            ["14", "Depth Anything", "image_tensor, final_mask", "depth_contrast", "Urgency"],
            ["15", "Urgency formula", "hazard, area, obstruction, depth", "urgency", "Review, Dashboard"],
            ["16", "Review update", "class, unsure, urgency, quality", "needs_person", "Dashboard"],
            ["17", "Duplicate check", "class, GPS, embedding", "case_id / merge_tag", "Dashboard"],
            ["18", "Redact + Dashboard", "all finals", "safe case record", "Officer actions"],
        ],
    )

    # 10
    doc.add_heading("10. Why this design is value passing", level=1)
    bullets(
        doc,
        [
            "Class probabilities are refined across ConvNeXt → DINOv2 → SigLIP → ViT.",
            "Masks are refined across YOLO → SegFormer → DeepLab → SAM2 → Mask Fusion.",
            "Depth depends on the final mask.",
            "Urgency depends on class hazard plus mask geometry plus depth.",
            "Duplicate checking depends on final class, GPS and DINOv2 embedding.",
            "Dashboard depends on the complete final packet.",
        ],
    )
    p(
        doc,
        "This is not an inference-time leaderboard. It is a sequential decision-support pipeline.",
        bold=True,
    )

    # 11
    doc.add_heading("11. Experimental anchors used in the design", level=1)
    bullets(
        doc,
        [
            "Primary evaluation set: 4,452 images with frozen grouped split 2893 / 667 / 445 / 447.",
            "Best compared classifier: ViT-B/16 test macro-F1 = 0.858.",
            "SigLIP test macro-F1 = 0.825.",
            "Best compared segmenter on masked test subset: DeepLabV3+ damage IoU = 0.581, mIoU = 0.691.",
            "Urgency weights: 0.40 / 0.25 / 0.20 / 0.15.",
            "Ethics constraint: no automatic parking fines.",
        ],
    )

    # 12
    doc.add_heading("12. Scope and honesty statement", level=1)
    bullets(
        doc,
        [
            "This document is the advanced pipeline design for lecturer review.",
            "Completed work includes frozen-split comparisons, urgency formulation, conformal study, duplicate design and an online dashboard/mobile demonstration.",
            "SegMAN was planned but not trained; no SegMAN result is claimed.",
            "Depth is relative only; centimetre depth is not claimed.",
            "A single end-to-end cascade accuracy number for the full multi-model chain should be reported only after that full chain is evaluated as one integrated system.",
        ],
    )

    # 13
    doc.add_heading("13. Conclusion", level=1)
    p(
        doc,
        "UrbanRepair360 is designed as a municipal decision-support pipeline. "
        "Classification models establish and refine the issue type; masking models locate and refine the damage region; "
        "geometry and urgency quantify priority; and operational stages handle uncertainty, duplicates, privacy and officer review. "
        "By passing values from stage to stage, the system produces a more complete and auditable case than a single isolated model output.",
    )

    OUT_REPORTS.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_REPORTS)
    doc.save(OUT_DOWNLOADS)
    print("saved", OUT_REPORTS)
    print("saved", OUT_DOWNLOADS)
    print("flow", flow)


if __name__ == "__main__":
    main()
