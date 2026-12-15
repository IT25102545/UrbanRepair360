"""Rebuild UrbanRepair360_Pipeline_.docx with Classification -> SAM2 -> Human review -> Segmentation."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

OUT = Path(r"c:\Users\User\Downloads\UrbanRepair360_Pipeline_.docx")
OUT_REPORTS = Path(r"d:\PROJECTS\AIML NEW\reports\UrbanRepair360_Pipeline_.docx")
FLOW = Path(r"C:\Users\User\.cursor\projects\d-PROJECTS-AIML-NEW\assets\UrbanRepair360_Pipeline_Flow_SAM2.jpg")
FLOW_DL = Path(r"c:\Users\User\Downloads\UrbanRepair360_Pipeline_Flow.jpg")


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


def model_block(doc, title, member, task, what, checks, why, vin, vout, passes_to, note=None):
    doc.add_heading(title, level=3)
    p(doc, f"Member: {member}", bold=True)
    p(doc, f"Task type: {task}", bold=True)
    p(doc, "What this model / stage does", bold=True)
    bullets(doc, what)
    p(doc, "What it checks / looks for", bold=True)
    bullets(doc, checks)
    p(doc, "Why it is used in this position", bold=True)
    bullets(doc, why)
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
    for s in doc.sections:
        s.top_margin = Inches(0.75)
        s.bottom_margin = Inches(0.75)
        s.left_margin = Inches(0.85)
        s.right_margin = Inches(0.85)

    p(doc, "Sri Lanka Institute of Information Technology", 14, bold=True, center=True)
    p(doc, "Faculty of Computing", 11, center=True)
    p(doc, "IT2011 – Artificial Intelligence and Machine Learning", 11, center=True)
    p(doc, "Year 2, Semester 1 – 2026", 11, center=True)
    p(doc, "", 11, center=True)
    p(doc, "UrbanRepair360", 22, bold=True, center=True)
    p(doc, "Detailed System Pipeline Design for Lecturer Review", 13, bold=True, center=True)
    p(
        doc,
        "Value-Passing Architecture: Classification → SAM2 + Human Mask Review → Segmentation → Geometry → Urgency → Dashboard",
        11,
        center=True,
    )
    p(doc, "Group 23", 12, bold=True, center=True)

    table(
        doc,
        ["Member", "ID", "Classification", "Masking / system contribution"],
        [
            ["Samarakoon M. S. A. D. (Leader)", "IT25102545", "Random Forest quality gate", "Mask Fusion, Urgency, Dashboard"],
            ["Fonseka D. V. A. N.", "IT25102546", "ConvNeXt V2", "DeepLabV3+"],
            ["Weerasinghe R. A.", "IT25102547", "DINOv2 (+ embedding)", "YOLOv8n-seg, Duplicate rule"],
            ["Wimalasiri K. T. M.", "IT25102543", "SigLIP", "SegFormer-B2, Letterbox, Conformal"],
            ["Herath H. M. S. N.", "IT25102548", "ViT-B/16", "SAM2 proposal + Depth Anything V2"],
        ],
    )

    doc.add_heading("1. Purpose of this document", level=1)
    p(
        doc,
        "This document explains the UrbanRepair360 value-passing pipeline. "
        "Each stage receives outputs from the previous stage and improves the municipal case. "
        "The updated masking path is: classification first, then SAM2 mask proposal with human review, "
        "then trained segmentation models that refine the approved mask.",
    )
    bullets(
        doc,
        [
            "Research comparison selected strong models on a frozen split.",
            "System pipeline design arranges those models in a fixed value-passing order.",
            "SAM2 is placed after classification and before segmentation, with human mask review.",
        ],
    )

    doc.add_heading("2. System objective", level=1)
    p(
        doc,
        "UrbanRepair360 converts one street photograph into an auditable repair case: issue class, damage mask, "
        "relative geometry, urgency, human-review flags, duplicate status and officer dashboard output.",
    )
    p(doc, "Seven classes: littering_garbage, vandalism, broken_road_sign, damaged_road, illegal_parking, mixed_issues, pothole.")

    doc.add_heading("3. Pipeline flow diagram", level=1)
    p(
        doc,
        "Figure 1 shows the corrected order. After the classification chain, SAM2 proposes a damage mask. "
        "A human reviews that mask. The approved mask is then passed into the segmentation chain.",
    )
    if FLOW.exists():
        doc.add_picture(str(FLOW), width=Inches(6.3))
        FLOW_DL.write_bytes(FLOW.read_bytes())
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = cap.add_run(
            "Figure 1. UrbanRepair360 value-passing pipeline with SAM2 + human review before segmentation."
        )
        font(run, size=10, italic=True)
    p(doc, "Compact textual flow:", bold=True)
    p(
        doc,
        "Audit → Letterbox → GPS → ConvNeXt → DINOv2 → SigLIP → ViT → Random Forest → "
        "Conformal/Router → SAM2 propose mask → Human review mask → YOLO-seg → SegFormer → "
        "DeepLabV3+ → Mask Fusion → Depth Anything → Urgency → Needs a person / Duplicate / Redact → Dashboard",
        italic=True,
    )

    doc.add_heading("4. Why SAM2 is placed after classification and before segmentation", level=1)
    bullets(
        doc,
        [
            "Classification first decides the issue type (final_class).",
            "SAM2 then proposes where the damage region is in the image.",
            "A human reviews the SAM2 mask (accept / correct / reject).",
            "Approved mask is passed to segmentation models for refinement and measurement.",
            "This matches the project practice: SAM2 proposal + human-checked masks support the segmentation path.",
        ],
    )
    p(
        doc,
        "Important distinction: SAM2 human review is mask checking. "
        "Later Needs a person is officer review of the municipal case (for example illegal parking or urgency 4).",
        italic=True,
    )

    doc.add_heading("5. Model inventory", level=1)
    doc.add_heading("5.1 Classification models", level=2)
    table(
        doc,
        ["Order", "Model", "Member", "Output"],
        [
            ["1", "ConvNeXt V2", "Fonseka", "class_probs_1"],
            ["2", "DINOv2", "Weerasinghe", "class_probs_2 + embedding"],
            ["3", "SigLIP", "Wimalasiri", "class_probs_3"],
            ["4", "ViT-B/16", "Herath", "final_class + hazard"],
            ["5", "Random Forest", "Samarakoon", "quality_ok"],
        ],
    )
    doc.add_heading("5.2 SAM2 + human mask review", level=2)
    table(
        doc,
        ["Order", "Stage", "Member / role", "Output"],
        [
            ["1", "SAM2 mask proposal", "Herath", "proposed_mask"],
            ["2", "Human mask review", "Annotator / team check", "approved_mask"],
        ],
    )
    doc.add_heading("5.3 Segmentation models after approved SAM2 mask", level=2)
    table(
        doc,
        ["Order", "Model", "Member", "Output"],
        [
            ["1", "YOLOv8n-seg", "Weerasinghe", "mask_1_coarse"],
            ["2", "SegFormer-B2", "Wimalasiri", "mask_2_refined"],
            ["3", "DeepLabV3+", "Fonseka", "mask_3_strong"],
            ["4", "Mask Fusion", "Samarakoon", "final_mask + area + obstruction"],
        ],
    )
    p(
        doc,
        "SegMAN was planned in research design but not trained; no SegMAN score is claimed.",
        italic=True,
    )

    # Preparation
    doc.add_heading("6. Block A – Preparation", level=1)
    doc.add_heading("6.1 Audit", level=2)
    p(doc, "Reject blank/mosaic/unusable photos. Output: clean_image.")
    doc.add_heading("6.2 Letterbox (Wimalasiri)", level=2)
    p(doc, "Square pad without stretch. Output: image_tensor.")
    doc.add_heading("6.3 GPS (parallel)", level=2)
    p(doc, "Capture lat/lon when available. No mean GPS imputation. Output: lat, lon, place.")

    # Classification
    doc.add_heading("7. Block B – Classification chain", level=1)
    p(
        doc,
        "Class_probs means seven class probability scores. Example: pothole 0.55, damaged_road 0.25, litter 0.10, .... "
        "Each classifier updates those scores. ViT locks final_class.",
    )

    model_block(
        doc,
        "7.1 ConvNeXt V2",
        "Fonseka",
        "Classification",
        [
            "Reads local visual patterns in the image.",
            "Checks asphalt texture, crack patterns, litter cues, sign edges and parking-related cues.",
            "Measures first seven-class probability vector.",
        ],
        ["Road texture", "Hole-like depressions", "Litter clutter", "Sign/vehicle cues"],
        [
            "Good first deep CNN reader.",
            "Creates class_probs_1 prior for the next classifier.",
        ],
        "image_tensor",
        "class_probs_1",
        "Passes class_probs_1 to DINOv2.",
    )
    model_block(
        doc,
        "7.2 DINOv2",
        "Weerasinghe",
        "Classification + embedding",
        [
            "Refines class probabilities using self-supervised features.",
            "Creates embedding fingerprint for later duplicate checks.",
        ],
        ["Global scene features", "Whether to raise/lower previous class belief", "Stable fingerprint cues"],
        [
            "Placed second to improve ConvNeXt’s first guess.",
            "Embedding is created once and reused later.",
        ],
        "image_tensor + class_probs_1",
        "class_probs_2 + embedding",
        "Passes class_probs_2 to SigLIP; stores embedding for duplicates.",
    )
    model_block(
        doc,
        "7.3 SigLIP",
        "Wimalasiri",
        "Classification",
        [
            "Refines class probabilities with vision-language meaning.",
            "Helps separate classes that look partly similar but mean different municipal actions.",
        ],
        ["Class word meaning vs image evidence", "pothole vs damaged_road confusion", "litter vs mixed issues"],
        [
            "Municipal classes are semantic categories.",
            "Placed before ViT so final decision gets cleaned probabilities.",
        ],
        "image_tensor + class_probs_2",
        "class_probs_3",
        "Passes class_probs_3 to ViT-B/16.",
    )
    model_block(
        doc,
        "7.4 ViT-B/16",
        "Herath",
        "Classification",
        [
            "Makes the final class decision using global image context.",
            "Outputs final_class, confidence and hazard prior.",
        ],
        ["Whole-scene consistency", "Final confidence", "Class-to-hazard mapping"],
        [
            "Best compared classifier (test macro-F1 0.858).",
            "final_class is required before SAM2 and segmentation.",
        ],
        "image_tensor + class_probs_3",
        "final_class + class_confidence + hazard",
        "Passes final_class/hazard to RF, router, SAM2 and later urgency.",
    )
    model_block(
        doc,
        "7.5 Random Forest quality gate",
        "Samarakoon",
        "Quality gate",
        [
            "Checks whether the photo/features are trustworthy with the chosen class.",
            "Does not replace ViT’s class label.",
        ],
        ["Blur/sharpness", "Darkness/over-exposure", "Low-trust photo conditions"],
        [
            "Deep models can still be confident on weak photos.",
            "Gate runs before SAM2/segmentation routing.",
        ],
        "quality features + final_class",
        "quality_ok",
        "Passes quality_ok to router/review logic.",
    )

    doc.add_heading("7.6 Conformal check and router", level=3)
    bullets(
        doc,
        [
            "Conformal builds prediction_set and unsure_flag from classifier scores.",
            "Router uses final_class, quality_ok and unsure_flag.",
            "Damage-like classes continue to SAM2 mask proposal.",
            "Illegal parking / low quality / unsure seed Needs a person for officer case review.",
        ],
    )
    p(
        doc,
        "Honesty note: conformal was studied with ConvNeXt and often produced singleton sets; policy review remains necessary.",
        italic=True,
    )

    # SAM2 block - KEY UPDATE
    doc.add_heading("8. Block C – SAM2 mask proposal and human review", level=1)
    p(
        doc,
        "This block is the corrected alignment. SAM2 is not after DeepLab in this document. "
        "SAM2 runs after classification and before segmentation.",
        bold=True,
    )

    model_block(
        doc,
        "8.1 SAM2 – propose damage mask",
        "Herath",
        "Mask proposal (pre-segmentation)",
        [
            "Uses the classified image and final_class context to propose a damage region mask.",
            "Draws a candidate pixel mask for the likely damaged area.",
            "Provides a spatial starting point for human checking and later segmentation refinement.",
        ],
        [
            "Likely damage region after class is known",
            "Object/region boundary candidates",
            "Whether a maskable region exists for this class",
        ],
        [
            "Classification should happen first so SAM2 focuses on the decided issue type.",
            "Segmentation models should not start from nothing; they receive an approved SAM2 mask.",
            "This matches the project statement that SAM2 proposals were human-reviewed.",
        ],
        "image_tensor + final_class",
        "proposed_mask",
        "Passes proposed_mask to Human Mask Review.",
    )

    model_block(
        doc,
        "8.2 Human mask review",
        "Annotator / team human check",
        "Human-in-the-loop mask quality control",
        [
            "A person inspects the SAM2 proposed mask.",
            "The person accepts, corrects, or rejects the proposal.",
            "Only approved masks continue into the segmentation chain.",
            "This is mask review, not the later officer Needs-a-person case review.",
        ],
        [
            "Whether SAM2 covered the real damage",
            "Whether mask edges are acceptable",
            "Whether the mask should be edited before segmentation",
        ],
        [
            "Human review here ensures segmentation receives trustworthy spatial supervision/proposal.",
            "It is placed immediately after SAM2 and before YOLO/SegFormer/DeepLab.",
            "This is the stage corresponding to: SAM2 result is checked by a human, then sent to segmentation.",
        ],
        "proposed_mask + image_tensor + final_class",
        "approved_mask",
        "Passes approved_mask to the segmentation chain (YOLO → SegFormer → DeepLab).",
        note="If rejected, the case can be re-prompted/re-masked or flagged for extra review.",
    )

    # Segmentation after SAM2
    doc.add_heading("9. Block D – Segmentation chain after approved SAM2 mask", level=1)
    p(
        doc,
        "Segmentation models refine the human-approved SAM2 mask and produce stronger damage localization. "
        "In this project segmentation and masking mean damage versus background localization.",
    )

    model_block(
        doc,
        "9.1 YOLOv8n-seg",
        "Weerasinghe",
        "Segmentation / masking",
        [
            "Starts from approved_mask and image.",
            "Produces a fast coarse segmentation refinement.",
        ],
        ["Coarse damage region update", "Fast localization around approved mask"],
        [
            "First automatic segmenter after human-approved SAM2 mask.",
            "Fast coarse refinement before transformer/CNN segmenters.",
        ],
        "image_tensor + approved_mask + final_class",
        "mask_1_coarse",
        "Passes mask_1_coarse to SegFormer-B2.",
    )
    model_block(
        doc,
        "9.2 SegFormer-B2",
        "Wimalasiri",
        "Segmentation / masking",
        [
            "Refines YOLO’s coarse mask with transformer scene structure.",
            "Improves region consistency.",
        ],
        ["Scene structure", "Mask grow/shrink corrections"],
        [
            "Placed after YOLO to refine the first automatic mask.",
            "Strong validation damage IoU in experiments.",
        ],
        "image_tensor + mask_1_coarse",
        "mask_2_refined",
        "Passes mask_2_refined to DeepLabV3+.",
    )
    model_block(
        doc,
        "9.3 DeepLabV3+",
        "Fonseka",
        "Segmentation / masking",
        [
            "Produces a strong semantic damage mask.",
            "Acts as main high-accuracy segmentation stage.",
        ],
        ["Fine damage/background separation", "Mask quality for area measurement"],
        [
            "Best tested damage IoU 0.581 and mIoU 0.691 on masked test subset.",
            "Placed after SegFormer as strong segmenter.",
        ],
        "image_tensor + mask_2_refined",
        "mask_3_strong",
        "Passes mask_3_strong to Mask Fusion.",
    )
    model_block(
        doc,
        "9.4 Mask Fusion",
        "Samarakoon",
        "Mask fusion and measurement",
        [
            "Combines segmentation outputs into one official final_mask.",
            "Measures area and obstruction for urgency.",
        ],
        ["Official mask selection", "Damage size", "Lower-road obstruction"],
        [
            "Later stages need one official mask, not many proposals.",
            "Converts masks into numeric geometry features.",
        ],
        "approved_mask + mask_1_coarse + mask_2_refined + mask_3_strong",
        "final_mask + area + obstruction",
        "Passes final_mask, area, obstruction to Depth and Urgency.",
    )

    # Decision
    doc.add_heading("10. Block E – Geometry, urgency, officer review and dashboard", level=1)
    model_block(
        doc,
        "10.1 Depth Anything V2",
        "Herath",
        "Geometry",
        [
            "Estimates relative depth inside final_mask only.",
            "Outputs depth_contrast for urgency.",
        ],
        ["Relative depth contrast inside damage region"],
        [
            "Depends on final_mask, so placed after Mask Fusion.",
            "Relative depth only; no centimetre claim.",
        ],
        "image_tensor + final_mask",
        "depth_contrast",
        "Passes depth_contrast to urgency formula.",
        note="No centimetre pothole depth without camera calibration.",
    )

    doc.add_heading("10.2 Urgency formula – Samarakoon", level=3)
    bullets(
        doc,
        [
            "Inputs: hazard + area + obstruction + depth_contrast",
            "Weights: 0.40 / 0.25 / 0.20 / 0.15",
            "Output: urgency 1–4",
        ],
    )

    doc.add_heading("10.3 Officer human review (Needs a person)", level=3)
    p(
        doc,
        "This is different from SAM2 mask human review. Here an officer reviews the municipal case before hard action.",
        bold=True,
    )
    bullets(
        doc,
        [
            "Triggered by illegal parking, conformal unsure, urgency 4, or failed quality gate.",
            "No automatic parking fines.",
        ],
    )

    doc.add_heading("10.4 Duplicate, redact, dashboard", level=3)
    bullets(
        doc,
        [
            "Duplicate uses final_class + GPS + DINOv2 embedding.",
            "Redact privacy details after ML and before storage.",
            "Dashboard receives the full case packet for officer actions.",
        ],
    )

    doc.add_heading("11. Complete value-passing table", level=1)
    table(
        doc,
        ["Stage", "Model / module", "Receives", "Produces", "Passes to"],
        [
            ["0", "Audit", "raw photo", "clean_image", "Letterbox"],
            ["1", "Letterbox", "clean_image", "image_tensor", "ML stages"],
            ["2", "GPS", "device location", "lat, lon", "Duplicate/Dashboard"],
            ["3", "ConvNeXt", "image_tensor", "class_probs_1", "DINOv2"],
            ["4", "DINOv2", "image_tensor, class_probs_1", "class_probs_2, embedding", "SigLIP; Duplicate"],
            ["5", "SigLIP", "image_tensor, class_probs_2", "class_probs_3", "ViT"],
            ["6", "ViT", "image_tensor, class_probs_3", "final_class, hazard", "RF/Router/SAM2/Urgency"],
            ["7", "Random Forest", "features, final_class", "quality_ok", "Router"],
            ["8", "Conformal + Router", "scores, class, quality", "unsure_flag, path", "SAM2 path"],
            ["9", "SAM2", "image_tensor, final_class", "proposed_mask", "Human mask review"],
            ["10", "Human mask review", "proposed_mask", "approved_mask", "Segmentation chain"],
            ["11", "YOLOv8n-seg", "image, approved_mask", "mask_1_coarse", "SegFormer"],
            ["12", "SegFormer-B2", "image, mask_1", "mask_2_refined", "DeepLab"],
            ["13", "DeepLabV3+", "image, mask_2", "mask_3_strong", "Mask Fusion"],
            ["14", "Mask Fusion", "approved + seg masks", "final_mask, area, obstruction", "Depth/Urgency"],
            ["15", "Depth Anything", "image, final_mask", "depth_contrast", "Urgency"],
            ["16", "Urgency formula", "hazard, area, obstruction, depth", "urgency", "Officer review"],
            ["17", "Needs a person", "class/unsure/urgency/quality", "needs_person", "Dashboard"],
            ["18", "Duplicate + Redact + Dashboard", "all finals", "case record", "Officer actions"],
        ],
    )

    doc.add_heading("12. Two kinds of human review in this pipeline", level=1)
    table(
        doc,
        ["Review type", "Where", "What is checked", "Purpose"],
        [
            ["SAM2 mask human review", "After SAM2, before segmentation", "Damage mask quality", "Approve spatial mask for segmentation"],
            ["Needs a person", "After urgency / rules", "Municipal case decision", "Officer review before hard action"],
        ],
    )

    doc.add_heading("13. Experimental anchors", level=1)
    bullets(
        doc,
        [
            "Frozen split primary set: 4,452 images (2893 / 667 / 445 / 447).",
            "Best classifier: ViT-B/16 test macro-F1 0.858.",
            "Best tested segmenter: DeepLabV3+ damage IoU 0.581, mIoU 0.691.",
            "Urgency weights: 0.40 / 0.25 / 0.20 / 0.15.",
            "Ethics: no automatic parking fines.",
        ],
    )

    doc.add_heading("14. Scope and honesty", level=1)
    bullets(
        doc,
        [
            "This document is the advanced value-passing pipeline design with corrected SAM2 placement.",
            "SAM2 + human mask review is aligned after classification and before segmentation.",
            "SegMAN was planned but not trained.",
            "Depth is relative only.",
            "End-to-end cascade score should be claimed only after full integrated evaluation.",
        ],
    )

    doc.add_heading("15. Conclusion", level=1)
    p(
        doc,
        "In the updated UrbanRepair360 pipeline, classification decides the issue type, SAM2 proposes the damage mask, "
        "a human reviews that mask, and segmentation models then refine the approved mask. "
        "Geometry, urgency, officer review and dashboard stages complete the municipal case. "
        "This keeps value passing clear and matches the stated SAM2 human-review practice.",
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT_REPORTS.parent.mkdir(parents=True, exist_ok=True)
    try:
        doc.save(OUT)
        print("saved", OUT)
    except PermissionError:
        alt = OUT.with_name("UrbanRepair360_Pipeline_UPDATED.docx")
        doc.save(alt)
        print("locked; saved", alt)
    doc.save(OUT_REPORTS)
    print("saved", OUT_REPORTS)


if __name__ == "__main__":
    main()
