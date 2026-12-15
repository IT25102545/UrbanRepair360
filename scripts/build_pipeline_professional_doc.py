"""Build a clear, professional UrbanRepair360 pipeline document."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

OUT = Path(r"c:\Users\User\Downloads\UrbanRepair360_Pipeline_.docx")
OUT_ALT = Path(r"c:\Users\User\Downloads\UrbanRepair360_Pipeline_UPDATED.docx")
OUT_PRO = Path(r"c:\Users\User\Downloads\UrbanRepair360_Pipeline_PROFESSIONAL.docx")
OUT_SYS = Path(r"c:\Users\User\Downloads\UrbanRepair360_System_Pipeline.docx")
OUT_REPORTS = Path(r"d:\PROJECTS\AIML NEW\reports\UrbanRepair360_Pipeline_.docx")
FLOW = Path(r"C:\Users\User\.cursor\projects\d-PROJECTS-AIML-NEW\assets\UrbanRepair360_Pipeline_Flow_SAM2.jpg")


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
    para.paragraph_format.space_before = Pt(0)


def labeled(doc, label: str, text: str):
    para = doc.add_paragraph()
    r1 = para.add_run(f"{label}: ")
    font(r1, size=11, bold=True)
    r2 = para.add_run(text)
    font(r2, size=11)
    para.paragraph_format.space_after = Pt(4)
    para.paragraph_format.space_before = Pt(0)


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


def component(
    doc,
    title: str,
    overview: str,
    looks_for: str,
    function: str,
    position: str,
    inputs: str,
    outputs: str,
    passed_to: str,
    note: str | None = None,
):
    doc.add_heading(title, level=2)
    p(doc, overview)
    labeled(doc, "What it looks for in the photo", looks_for)
    labeled(doc, "What it does", function)
    labeled(doc, "Why it is used in this position", position)
    labeled(doc, "Input values received", inputs)
    labeled(doc, "Output values produced", outputs)
    labeled(doc, "Values passed to the next stage", passed_to)
    if note:
        labeled(doc, "Note", note)


def main():
    doc = Document()
    for s in doc.sections:
        s.top_margin = Inches(0.75)
        s.bottom_margin = Inches(0.75)
        s.left_margin = Inches(0.85)
        s.right_margin = Inches(0.85)

    # Cover
    p(doc, "Sri Lanka Institute of Information Technology", 13, bold=True, center=True)
    p(doc, "Faculty of Computing", 11, center=True)
    p(doc, "IT2011 – Artificial Intelligence and Machine Learning", 11, center=True)
    p(doc, "Year 2, Semester 1 – 2026", 11, center=True)
    p(doc, "", 8, center=True)
    p(doc, "UrbanRepair360", 20, bold=True, center=True)
    p(doc, "System Pipeline Specification", 13, bold=True, center=True)
    p(
        doc,
        "A Value-Passing Architecture for Municipal Image Classification, Mask Proposal, Segmentation and Case Routing",
        11,
        center=True,
    )
    p(doc, "Group 23", 12, bold=True, center=True)

    table(
        doc,
        ["Member", "Student ID", "Primary contributions"],
        [
            ["Samarakoon M. S. A. D. (Leader)", "IT25102545", "Random Forest quality gate; mask fusion; urgency index; dashboard"],
            ["Fonseka D. V. A. N.", "IT25102546", "ConvNeXt V2 classification; DeepLabV3+ segmentation"],
            ["Weerasinghe R. A.", "IT25102547", "DINOv2 classification and embedding; YOLOv8n-seg; duplicate detection"],
            ["Wimalasiri K. T. M.", "IT25102543", "Letterbox preprocessing; SigLIP classification; SegFormer-B2; conformal prediction"],
            ["Herath H. M. S. N.", "IT25102548", "ViT-B/16 classification; SAM2 mask proposal; Depth Anything V2"],
        ],
    )

    doc.add_heading("1. Introduction", level=1)
    p(
        doc,
        "UrbanRepair360 takes a street photograph and turns it into a clear municipal repair case. "
        "The system identifies the issue type, finds and checks the damaged area, improves the damage outline, "
        "estimates how serious the case is, and shows the result on an officer dashboard.",
    )
    p(
        doc,
        "The design is value-passing. Each stage receives specific inputs from the previous stage and sends specific outputs to the next stage. "
        "Models were compared on a frozen dataset split; this document describes how the selected components work together in one system.",
    )

    doc.add_heading("2. Processing overview", level=1)
    p(doc, "The pipeline has five main blocks:")
    bullets(
        doc,
        [
            "Preparation: clean the image, resize it safely, and capture GPS if available",
            "Classification: decide the issue type (for example crack, litter, or illegal parking)",
            "SAM2 mask proposal and human mask check: mark the damaged area and confirm it",
            "Segmentation: improve the damage outline for measurement",
            "Decision support: estimate relative depth, compute urgency, review the case, and show it on the dashboard",
        ],
    )

    if FLOW.exists():
        doc.add_picture(str(FLOW), width=Inches(6.2))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = cap.add_run("Figure 1. UrbanRepair360 end-to-end value-passing pipeline.")
        font(run, size=10, italic=True)

    p(doc, "Full processing order", bold=True)
    p(
        doc,
        "Audit → Letterbox → GPS → ConvNeXt → DINOv2 → SigLIP → ViT-B/16 → Random Forest → "
        "Conformal routing → SAM2 mask proposal → Human mask verification → YOLOv8n-seg → "
        "SegFormer-B2 → DeepLabV3+ → Mask Fusion → Depth Anything V2 → Urgency index → "
        "Case review / duplicate control / privacy redaction → Dashboard",
        italic=True,
    )

    doc.add_heading("3. Component inventory", level=1)
    doc.add_heading("3.1 Classification components", level=2)
    table(
        doc,
        ["Stage", "Component", "Owner", "Primary output"],
        [
            ["C1", "ConvNeXt V2", "Fonseka", "class_probs_1"],
            ["C2", "DINOv2", "Weerasinghe", "class_probs_2, embedding"],
            ["C3", "SigLIP", "Wimalasiri", "class_probs_3"],
            ["C4", "ViT-B/16", "Herath", "final_class, hazard"],
            ["C5", "Random Forest", "Samarakoon", "quality_ok"],
        ],
    )
    doc.add_heading("3.2 Mask proposal and verification", level=2)
    table(
        doc,
        ["Stage", "Component", "Owner / role", "Primary output"],
        [
            ["M1", "SAM2", "Herath", "proposed_mask"],
            ["M2", "Human mask verification", "Annotation review", "approved_mask"],
        ],
    )
    doc.add_heading("3.3 Segmentation components", level=2)
    table(
        doc,
        ["Stage", "Component", "Owner", "Primary output"],
        [
            ["S1", "YOLOv8n-seg", "Weerasinghe", "mask_1"],
            ["S2", "SegFormer-B2", "Wimalasiri", "mask_2"],
            ["S3", "DeepLabV3+", "Fonseka", "mask_3"],
            ["S4", "Mask Fusion", "Samarakoon", "final_mask, area, obstruction"],
        ],
    )
    doc.add_heading("3.4 Decision-support components", level=2)
    table(
        doc,
        ["Stage", "Component", "Owner / role", "Primary output"],
        [
            ["D1", "Depth Anything V2", "Herath", "depth_contrast"],
            ["D2", "Urgency index", "Samarakoon", "urgency (1–4)"],
            ["D3", "Case review rules", "System policy", "needs_person"],
            ["D4", "Duplicate detection", "Weerasinghe", "case_id / merge_tag"],
            ["D5", "Dashboard service", "Samarakoon", "officer case record"],
        ],
    )

    # Block A
    doc.add_heading("4. Block A — Preparation", level=1)

    component(
        doc,
        "4.1 Image audit",
        "This step checks whether the uploaded photo is usable before any AI model runs.",
        "Blank frames, mosaic or broken images, extreme blur, and other photos that cannot be understood as street evidence.",
        "Keeps good photos and rejects unusable ones.",
        "It runs first so bad images do not waste later model time or create wrong cases.",
        "Raw photograph from the user upload or device capture.",
        "clean_image if accepted, or a rejection status if the photo is unusable.",
        "If accepted, clean_image goes to the letterbox stage.",
    )

    component(
        doc,
        "4.2 Letterbox normalisation",
        "This step resizes the photo to a fixed square size for the models, without stretching the scene.",
        "The shape and size of the photo, so padding can be added around the edges when needed.",
        "Creates a standard model-ready image tensor while keeping the original proportions.",
        "It runs early so every later model receives the same image format.",
        "clean_image.",
        "image_tensor, plus simple resize and padding information.",
        "image_tensor goes to classification, SAM2 and segmentation.",
        note="Owner: Wimalasiri.",
    )

    component(
        doc,
        "4.3 Geospatial capture",
        "This step records where the report was taken, if location data is available.",
        "Latitude, longitude and any place name provided by the device or photo metadata.",
        "Stores location for map display and duplicate checking. Missing GPS is left blank; it is not invented.",
        "Location is saved early so later stages can use it even if some visual steps fail.",
        "Device location services and/or photo metadata.",
        "lat, lon, place (may be empty).",
        "lat, lon and place go to duplicate detection and the dashboard.",
    )

    # Block B
    doc.add_heading("5. Block B — Classification", level=1)
    p(
        doc,
        "Classification answers one main question: what type of municipal issue is in the photo? "
        "Several models work in sequence. Each model updates the class probabilities. "
        "ViT-B/16 makes the final class decision used by the rest of the system.",
    )

    component(
        doc,
        "5.1 ConvNeXt V2",
        "ConvNeXt V2 is the first deep model that looks at the photo and suggests the issue type.",
        "Local visual clues such as road texture, cracks, holes, litter, damaged signs, overgrown plants and parking scenes.",
        "Gives a first probability score for each of the seven issue classes.",
        "It starts the classification chain because it is strong at reading everyday visual patterns in the photo.",
        "image_tensor.",
        "class_probs_1 (probability for each class).",
        "class_probs_1 goes to DINOv2.",
        note="Owner: Fonseka.",
    )

    component(
        doc,
        "5.2 DINOv2",
        "DINOv2 improves the class suggestion and also creates a compact visual fingerprint of the whole photo.",
        "The overall scene, not only small textures — for example whether the photo looks like a road defect, waste pile or parking problem.",
        "Updates the class probabilities and creates an embedding used later to find similar or duplicate reports.",
        "It comes after ConvNeXt so the first class guess can be improved with a model that understands wider scene similarity.",
        "image_tensor, class_probs_1.",
        "class_probs_2, embedding.",
        "class_probs_2 goes to SigLIP. The embedding is kept for later duplicate detection.",
        note="Owner: Weerasinghe.",
    )

    component(
        doc,
        "5.3 SigLIP",
        "SigLIP checks the photo against the meaning of each class name, using both vision and language.",
        "Whether the image content matches class ideas such as “road crack”, “litter”, or “illegal parking”.",
        "Updates the class probabilities again by comparing the photo with class text meaning.",
        "It is used here to reduce confusion between classes that look similar but mean different municipal problems.",
        "image_tensor, class_probs_2.",
        "class_probs_3.",
        "class_probs_3 goes to ViT-B/16.",
        note="Owner: Wimalasiri.",
    )

    component(
        doc,
        "5.4 ViT-B/16",
        "ViT-B/16 makes the final decision about the issue class.",
        "The full photo as a whole, combining local damage and wider street context into one class choice.",
        "Selects the final class, reports confidence, and assigns a hazard level linked to that class.",
        "It is the last classifier because it performed best in our test comparison (macro-F1 = 0.858).",
        "image_tensor, class_probs_3.",
        "final_class, class_confidence, hazard.",
        "final_class and hazard go to the quality gate, routing, SAM2, segmentation and urgency. Confidence supports uncertainty checks.",
        note="Owner: Herath.",
    )

    component(
        doc,
        "5.5 Random Forest quality gate",
        "Random Forest checks whether the photo quality is good enough for automatic processing.",
        "Not the issue itself, but photo quality signs such as blur, poor lighting and weak composition.",
        "Outputs quality_ok. It does not change the final class chosen by ViT.",
        "It runs after the class decision so the system can warn when a class exists but the photo is too weak to trust fully.",
        "Image quality features, final_class.",
        "quality_ok.",
        "quality_ok goes to routing and officer case review.",
        note="Owner: Samarakoon.",
    )

    component(
        doc,
        "5.6 Uncertainty assessment and routing",
        "This step checks how sure the classifiers are, then chooses the next path.",
        "The strength and clarity of the class scores, not new visual details in the photo.",
        "Creates a prediction set and an unsure flag. Clear damage cases go to SAM2. Uncertain or sensitive cases are marked for person review.",
        "It sits between classification and SAM2 so only suitable cases continue to mask proposal.",
        "Classifier scores, final_class, class_confidence, quality_ok.",
        "prediction_set, unsure_flag, route decision.",
        "The route decision and final_class go to SAM2. The unsure flag is kept for later officer review.",
        note="Conformal assessment owner: Wimalasiri. Routing is system logic.",
    )

    # Block C
    doc.add_heading("6. Block C — SAM2 mask proposal and human verification", level=1)
    p(
        doc,
        "After the system knows the issue type, it must find where the issue is in the photo. "
        "SAM2 draws a first damage outline. A person then checks that outline before later models improve it.",
    )

    component(
        doc,
        "6.1 SAM2 mask proposal",
        "SAM2 finds the likely damaged or relevant region in the photo and draws a first mask.",
        "The object or damaged area linked to the chosen class — for example a cracked road patch, waste pile or parked vehicle region.",
        "Creates proposed_mask, a first map of the issue area versus background.",
        "It runs after classification so it knows what to look for, and before segmentation so later models start from a clear region proposal.",
        "image_tensor, final_class.",
        "proposed_mask.",
        "proposed_mask goes to human mask verification.",
        note="Owner: Herath.",
    )

    component(
        doc,
        "6.2 Human mask verification",
        "A person checks the SAM2 mask and accepts it, corrects it, or rejects it.",
        "Whether the drawn region correctly covers the real issue and does not include too much background.",
        "Produces approved_mask, which becomes the checked starting mask for segmentation.",
        "It is placed here so segmentation and measurements are based on a human-checked region, not only an automatic guess.",
        "proposed_mask, image_tensor, final_class.",
        "approved_mask if accepted or corrected; rejected masks do not continue to automatic refinement.",
        "approved_mask goes to YOLOv8n-seg.",
        note="This is a mask check. It is different from later officer case review (needs_person).",
    )

    # Block D
    doc.add_heading("7. Block D — Segmentation", level=1)
    p(
        doc,
        "Segmentation improves the checked mask so the system can measure the damaged area more carefully. "
        "Here, segmentation means separating the damage region from the background.",
    )

    component(
        doc,
        "7.1 YOLOv8n-seg",
        "YOLOv8n-seg makes a fast first automatic improvement of the approved mask.",
        "The rough shape and position of the damage or object already marked in the approved mask.",
        "Creates mask_1, a quick refined outline of the issue region.",
        "It is first in the segmentation chain because it is fast and gives a useful coarse mask for the next models.",
        "image_tensor, approved_mask, final_class.",
        "mask_1.",
        "mask_1 goes to SegFormer-B2.",
        note="Owner: Weerasinghe.",
    )

    component(
        doc,
        "7.2 SegFormer-B2",
        "SegFormer-B2 improves the mask so the damaged region is more consistent and better shaped.",
        "Region boundaries and whether neighbouring pixels belong to the same damage area.",
        "Creates mask_2, a cleaner mid-level segmentation result.",
        "It sits between YOLO and DeepLabV3+ to improve structure before the final high-accuracy pass.",
        "image_tensor, mask_1.",
        "mask_2.",
        "mask_2 goes to DeepLabV3+.",
        note="Owner: Wimalasiri. SegMAN was planned but not trained, so no SegMAN result is claimed.",
    )

    component(
        doc,
        "7.3 DeepLabV3+",
        "DeepLabV3+ produces the most accurate automatic damage mask in the chain.",
        "Fine detail between damage and background, including clearer edges needed for area measurement.",
        "Creates mask_3, the strongest single automatic segmentation output.",
        "It is near the end because it was the best segmenter in our masked test evaluation (damage IoU = 0.581; mIoU = 0.691).",
        "image_tensor, mask_2.",
        "mask_3.",
        "mask_3 goes to Mask Fusion.",
        note="Owner: Fonseka.",
    )

    component(
        doc,
        "7.4 Mask Fusion",
        "Mask Fusion combines the available masks into one official final mask and calculates size measures.",
        "Where the earlier masks agree or disagree, and how large the retained damage region is.",
        "Creates final_mask, then calculates area and obstruction values for urgency scoring.",
        "It runs last in segmentation so the official mask and measurements come from one combined result.",
        "approved_mask, mask_1, mask_2, mask_3.",
        "final_mask, area, obstruction.",
        "final_mask, area and obstruction go to depth estimation and the urgency index.",
        note="Owner: Samarakoon.",
    )

    # Block E
    doc.add_heading("8. Block E — Geometry, urgency and case operations", level=1)

    component(
        doc,
        "8.1 Depth Anything V2",
        "Depth Anything V2 estimates whether the damaged area looks relatively deep or raised compared with nearby surfaces.",
        "Relative near and far differences inside the final mask region.",
        "Creates depth_contrast, a relative severity cue. It does not claim exact centimetre depth.",
        "It runs after the final mask is ready so depth is measured on the official damage region.",
        "image_tensor, final_mask.",
        "depth_contrast (relative only).",
        "depth_contrast goes to the urgency index.",
        note="Owner: Herath.",
    )

    component(
        doc,
        "8.2 Urgency index",
        "The urgency index turns the case evidence into a priority level from 1 to 4.",
        "It does not look at the photo directly. It uses hazard, area, obstruction and relative depth contrast.",
        "Calculates a weighted score and maps it to urgency 1–4. Weights are 0.40, 0.25, 0.20 and 0.15.",
        "It comes after mask and depth results so priority reflects both the issue type and the measured severity.",
        "hazard, area, obstruction, depth_contrast.",
        "urgency (1, 2, 3 or 4).",
        "urgency goes to case-review rules and the dashboard.",
        note="Owner: Samarakoon.",
    )

    component(
        doc,
        "8.3 Officer case review",
        "This step decides whether a person must review the case before hard action.",
        "It does not look at new photo content. It checks decision rules such as illegal parking, high uncertainty, urgency 4, or poor photo quality.",
        "Sets needs_person when automatic hard action is not appropriate. The system does not issue automatic parking fines.",
        "It runs after urgency and quality signals are ready so human review is based on complete case evidence.",
        "final_class, unsure_flag, urgency, quality_ok.",
        "needs_person.",
        "needs_person goes to the dashboard case record.",
        note="Different from the earlier human mask verification after SAM2.",
    )

    component(
        doc,
        "8.4 Duplicate detection",
        "Duplicate detection checks whether this report is likely the same as an already open case.",
        "Matching class, nearby GPS location, and similar visual embedding from DINOv2.",
        "Creates a new case_id, or a merge_tag if the report appears to match an open case.",
        "It runs late so class, location and image similarity are all available for a stable match.",
        "final_class, lat, lon, embedding.",
        "case_id or merge_tag.",
        "case_id / merge_tag goes to the dashboard.",
        note="Owner: Weerasinghe.",
    )

    component(
        doc,
        "8.5 Privacy redaction and dashboard delivery",
        "This final step protects private details and sends the finished case to the officer dashboard.",
        "Parts of the photo that should be hidden before storage, and the completed case fields needed by officers.",
        "Creates a safe photo version and publishes the case record for municipal workflow.",
        "It is last so all AI outputs are complete before saving and display.",
        "All final fields, including photo, final_class, final_mask, urgency, needs_person and case identity.",
        "safe_photo and the officer-visible case record.",
        "The case enters the Queued / Needs a person / Repairing / Done workflow on the dashboard.",
        note="Dashboard owner: Samarakoon.",
    )

    doc.add_heading("9. Interface transfer summary", level=1)
    table(
        doc,
        ["From", "To", "Transferred fields"],
        [
            ["Audit", "Letterbox", "clean_image"],
            ["Letterbox", "Classifiers / SAM2 / Segmenters", "image_tensor"],
            ["ConvNeXt", "DINOv2", "class_probs_1"],
            ["DINOv2", "SigLIP", "class_probs_2"],
            ["DINOv2", "Duplicate detection", "embedding"],
            ["SigLIP", "ViT-B/16", "class_probs_3"],
            ["ViT-B/16", "RF / Router / SAM2 / Urgency", "final_class, hazard"],
            ["Random Forest", "Router / Case review", "quality_ok"],
            ["Router", "SAM2", "route decision, final_class"],
            ["SAM2", "Human mask verification", "proposed_mask"],
            ["Human mask verification", "Segmentation", "approved_mask"],
            ["YOLOv8n-seg", "SegFormer-B2", "mask_1"],
            ["SegFormer-B2", "DeepLabV3+", "mask_2"],
            ["DeepLabV3+", "Mask Fusion", "mask_3"],
            ["Mask Fusion", "Depth / Urgency", "final_mask, area, obstruction"],
            ["Depth Anything V2", "Urgency", "depth_contrast"],
            ["Urgency / policy", "Dashboard", "urgency, needs_person, case packet"],
        ],
    )

    doc.add_heading("10. Review points", level=1)
    table(
        doc,
        ["Review point", "Pipeline location", "What is checked", "Result"],
        [
            ["Mask verification", "After SAM2", "proposed_mask", "approved_mask for segmentation"],
            ["Officer case review", "After urgency and policy checks", "Whether a person must act", "needs_person on dashboard"],
        ],
    )

    doc.add_heading("11. Evaluation anchors used in component selection", level=1)
    bullets(
        doc,
        [
            "Primary evaluation set: 4,452 images with frozen grouped split 2,893 / 667 / 445 / 447.",
            "Selected final classifier: ViT-B/16, test macro-F1 = 0.858.",
            "Selected strong segmenter on the masked test subset: DeepLabV3+, damage IoU = 0.581, mIoU = 0.691.",
            "Urgency weights: 0.40 (hazard), 0.25 (area), 0.20 (obstruction), 0.15 (relative depth contrast).",
            "Operational rule: no automatic parking fines.",
        ],
    )

    doc.add_heading("12. Scope", level=1)
    bullets(
        doc,
        [
            "This document explains the integrated pipeline and the role of each component in simple professional terms.",
            "SegMAN was planned but not trained, so no SegMAN performance is claimed.",
            "Depth is relative only; exact centimetre depth is not claimed.",
            "A full end-to-end cascade score can be reported only after a dedicated integrated evaluation.",
        ],
    )

    doc.add_heading("13. Conclusion", level=1)
    p(
        doc,
        "UrbanRepair360 processes a street photo through clear stages. Classification finds the issue type. "
        "SAM2 proposes the damaged area and a person checks that mask. Segmentation improves the outline. "
        "Depth, urgency, review and dashboard stages complete the municipal case. "
        "Each model has a simple role, clear inputs, clear outputs, and a defined hand-off to the next stage.",
    )

    OUT_REPORTS.parent.mkdir(parents=True, exist_ok=True)
    saved = []
    for path in (OUT, OUT_ALT, OUT_PRO, OUT_SYS, OUT_REPORTS):
        try:
            doc.save(path)
            saved.append(str(path))
        except PermissionError:
            print("locked", path)
    for s in saved:
        print("saved", s)


if __name__ == "__main__":
    main()
