"""Write the UrbanRepair360 research report from saved metrics."""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

OUT = Path(r"d:\PROJECTS\AIML NEW\reports\UrbanRepair360_Research_Report.docx")
COPY = Path(r"C:\Users\User\Downloads\UrbanRepair360_Research_Report.docx")


def set_run_font(run, name="Times New Roman", size=12, bold=False, italic=False, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_p(doc, text, size=12, bold=False, italic=False, center=False, space_after=8, space_before=0):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold, italic=italic)
    return p


def add_h(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    for run in p.runs:
        set_run_font(run, size=16 if level == 1 else 13, bold=True, color=(0x1C, 0x24, 0x30))
    p.paragraph_format.space_before = Pt(14 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(6)
    return p


def shade_header(cell):
    tc = cell._tePr if hasattr(cell, "_tePr") else cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = tcPr.makeelement(qn("w:shd"), {
        qn("w:fill"): "1C2430",
        qn("w:val"): "clear",
    })
    tcPr.append(shd)


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.autofit = True
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        run = p.add_run(header)
        set_run_font(run, size=10, bold=True, color=(255, 255, 255))
        shade_header(cell)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = table.rows[r + 1].cells[c]
            cell.text = ""
            p = cell.paragraphs[0]
            run = p.add_run(str(value))
            set_run_font(run, size=10)
    doc.add_paragraph()
    return table


def main():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.4)
    section.right_margin = Cm(2.4)
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)

    add_p(doc, "Group 23", size=12, center=True, space_after=2)
    add_p(doc, "UrbanRepair360", size=22, bold=True, center=True, space_after=4)
    add_p(
        doc,
        "A grouped-split study of municipal issue classification, segmentation, relative geometry, and review safety",
        size=13, italic=True, center=True, space_after=8,
    )
    add_p(doc, "Advanced research report", size=12, center=True, space_after=2)
    add_p(doc, "4 October 2026", size=12, center=True, space_after=12)

    add_table(doc, ["Member", "Student ID", "Principal responsibility"], [
        ["Samarakoon S.M.S.T.", "IT25102545", "Photo checks, Random Forest, urgency formula, web dashboard"],
        ["Fonseka D. V. A. N.", "IT25102546", "GPS audit, logistic regression, ConvNeXt V2, DeepLabV3+"],
        ["Weerasinghe R. A.", "IT25102547", "Grouping and cleaning, DINOv2, YOLOv8-seg, duplicate candidates"],
        ["Wimalasiri K. T. M.", "IT25102543", "Letterbox scaling, SigLIP, SegFormer-B2, conformal safety"],
        ["Herath H. M. S. S.", "IT25102548", "Class taxonomy, ViT, Depth Anything V2"],
    ])

    add_h(doc, "Abstract")
    add_p(
        doc,
        "Cities receive photographs of litter, damaged signs, potholes, vandalism, and illegal parking, but an image label alone does not say how large the damage is, how urgent it is, or whether the prediction is safe to route. UrbanRepair360 studies that gap on the public Road Issues Detection collection. From 9,660 source files, a duplicate-aware audit retained 4,452 evaluation images and froze one grouped split: 2,893 train, 667 validation, 445 calibration, and 447 test. The primary classification metric was macro-F1. A non-learning control scored 0.224 on the held-out test. A Random Forest on image-quality features scored 0.510. Four fine-tuned vision models scored between 0.762 and 0.858, with ViT-B/16 the highest. On 484 human-corrected damage masks, DeepLabV3+, YOLOv8-seg, and SegFormer-B2 were compared by damage IoU. SegMAN remains the designated primary segmentation architecture; SegFormer-B2 is the transformer segmentation model that was trained. Depth Anything V2 supplied relative depth only. A fixed geometry-risk index mapped class hazard, damage area, obstruction, and depth contrast to urgency levels 1–4. Split conformal prediction on ConvNeXt V2 covered 97.5 percent of the test images, but every prediction set contained one class, so the set-size rule sent no photograph to a person. Duplicate search on the 1,318 images with filename GPS returned 252 candidate pairs. A web dashboard presents the photograph, class, formula urgency, review flag, and map pin. Two annotators then labelled urgency on 150 training masks and the same 64 validation masks. Their quadratic weighted kappa was 0.605. A class-only model and a four-feature model, both fit on the training labels only, stayed near 0.08–0.19 against those labels. The formula index did not match the labels either. No Sri Lankan external set and no before-and-after repair pairs were available, so those claims are not made.",
    )

    add_h(doc, "1. Introduction")
    add_p(
        doc,
        "Municipal maintenance begins with a photograph and ends with a decision: clean, repair, inspect, or leave for a person. A classifier that names the photograph answers only the first part of that decision. It does not measure the damaged region, it does not separate a cosmetic mark from a blocked lane, and it does not say when the output is too uncertain to route. UrbanRepair360 treats the photograph as one input to a maintenance case. The case contains a class, a damage mask where a person has checked it, relative geometric cues, an urgency level, a duplicate flag when GPS exists, and a rule for human review.",
    )
    add_p(
        doc,
        "The study uses the Road Issues Detection dataset released on Kaggle. The images are not a Sri Lankan municipal archive. Littering filenames of Street View style carry coordinates; the other classes generally do not. That pattern is recorded and is not repaired by inventing coordinates. The work therefore evaluates internal recognition and a transparent urgency index. It does not claim that the same scores would hold on independently photographed Sri Lankan streets.",
    )

    add_h(doc, "2. Research questions")
    add_p(doc, "The experiments address five questions that can be answered with the files already collected.")
    add_p(doc, "RQ1. On a leakage-controlled split, how far do vision transformers and ConvNeXt V2 lift macro-F1 above a quality-feature Random Forest and a non-learning control?")
    add_p(doc, "RQ2. On the same human-corrected masks, how do DeepLabV3+, YOLOv8-seg, and SegFormer-B2 compare in mean IoU and damage IoU?")
    add_p(doc, "RQ3. Can relative depth, damage area, and obstruction be combined into a four-level urgency index without claiming centimetre depth?")
    add_p(doc, "RQ4. Does split conformal prediction on the calibration images produce a useful human-review queue on the test images?")
    add_p(
        doc,
        "RQ5. On human urgency labels, does a model that sees damage area, obstruction, and relative depth agree with people more than a model that sees only the class hazard?",
    )
    add_p(
        doc,
        "Two questions remain open. A domain-gap test cannot be reported until an external Sri Lankan set exists. Repair verification cannot be reported until paired before-and-after photographs exist.",
    )

    add_h(doc, "3. Data")
    add_h(doc, "3.1 Audit and modelling set", level=2)
    add_p(
        doc,
        "The download contained 9,660 JPEG files in seven class folders: littering or garbage, vandalism, broken road sign, damaged road, illegal parking, mixed issues, and pothole. Every file was opened. Exact duplicates were grouped by cryptographic hash, and near-duplicates were grouped by perceptual hash so that copies of one scene could not fall into both train and test. Blank, near-white, mosaic, and unusable frames were removed. The official modelling set contains 4,452 images. Extra augmented copies were kept for training experiments only and were excluded from validation, calibration, and test.",
    )
    add_table(doc, ["Class", "Images", "Share"], [
        ["Vandalism", "1,814", "40.7%"],
        ["Littering / garbage", "1,318", "29.6%"],
        ["Broken road sign", "679", "15.3%"],
        ["Pothole", "480", "10.8%"],
        ["Damaged road", "99", "2.2%"],
        ["Illegal parking", "34", "0.8%"],
        ["Mixed issues", "28", "0.6%"],
        ["Total", "4,452", "100%"],
    ])
    add_p(doc, "Table 1. Official modelling set after the quality and duplicate audit.", italic=True, size=10)
    add_p(
        doc,
        "The class distribution is severely unbalanced. Accuracy is therefore a poor primary score: a model can look strong by recognising vandalism and litter while failing on damaged road, illegal parking, and mixed issues. Macro-F1, the unweighted mean of the seven class F1 scores, is the primary classification metric.",
    )

    add_h(doc, "3.2 Frozen split", level=2)
    add_p(
        doc,
        "One split was drawn with seed 42 and then frozen. Images that shared a group identifier stayed in the same pile. Later models were required to read the same manifest. The test pile was scored after validation selection and was not used to choose epochs or thresholds.",
    )
    add_table(doc, ["Split", "Images", "Role"], [
        ["Train", "2,893", "Fit model weights"],
        ["Validation", "667", "Choose the saved epoch"],
        ["Calibration", "445", "Set the conformal threshold only"],
        ["Test", "447", "Report once"],
    ])
    add_p(doc, "Table 2. Frozen grouped split, seed 42. Later models read this manifest.", italic=True, size=10)
    add_p(
        doc,
        "Filename GPS was present for 1,318 littering images and for none of the other classes. Latitude and longitude were not imputed. A missing-GPS indicator was allowed as a feature. Using the coordinates themselves would have marked littering by source rather than by appearance.",
    )

    add_h(doc, "3.3 Masks", level=2)
    add_p(
        doc,
        "The source collection has class labels, not pixel masks. SAM 2 proposed candidate regions. A person accepted or rejected them. The segmentation, depth, and urgency-index experiments use the 484 checked masks that were available: 324 train, 64 validation, 48 calibration, and 48 test. This is smaller than the 1,500-mask target in the project design. Scores below are therefore estimates on a verified subset, not on all 4,452 images.",
    )

    add_h(doc, "4. Methods")
    add_h(doc, "4.1 Classification", level=2)
    add_p(
        doc,
        "Three controls were fit before the neural models. The heuristic control used filename GPS as evidence for litter, overlay colours as evidence for a parking-detector screen, and filename keywords otherwise; if none of those fired, it predicted the majority class among the remaining rules, pothole. It did not read the folder name. Logistic regression and a Random Forest used the same quality measurements: brightness, dark fraction, blur, content fraction, overlay, and a missing-GPS flag. They did not use raw latitude, longitude, width, or height. The forest was selected on validation macro-F1.",
    )
    add_p(
        doc,
        "Four ImageNet-initialised models were then fine-tuned on the frozen train pile: ConvNeXt V2 Base, DINOv2 Base with the backbone frozen, SigLIP Base, and ViT-B/16. SigLIP was also scored zero-shot on the validation pile before fine-tuning. Each neural model saved the epoch with the best validation macro-F1 and was applied once to the 447 test images. No test score was used to resume training.",
    )

    add_h(doc, "4.2 Segmentation", level=2)
    add_p(
        doc,
        "Segmentation was binary: damage versus background. The designated primary architecture in the project design is SegMAN. A trainable SegMAN checkpoint was not available for this experiment, so SegMAN was not fit. The trained comparison is DeepLabV3+ with a ResNet-50 encoder, YOLOv8n-seg, and SegFormer-B2 initialised from the MIT-B2 checkpoint. Class loss weighted the damage class more heavily than the background. The selection metric on validation was damage IoU, the intersection-over-union of the damage class. Mean IoU across damage and background is reported beside it.",
    )

    add_h(doc, "4.3 Relative geometry and the urgency index", level=2)
    add_p(
        doc,
        "Depth Anything V2 Small produced a dense relative-depth map for each masked image. Predicted depth was scaled to the unit interval inside that image. Three summaries were stored: the fraction of the image covered by the mask, the fraction of the lower half of the image covered by the mask, and the absolute difference between mean relative depth inside and outside the mask. These numbers are not depths in centimetres. A monocular network has no metric scale unless the camera is calibrated.",
    )
    add_p(
        doc,
        "The urgency index is a fixed weighted sum, not a model trained on human severity marks. The weights are class hazard 0.40, damage area 0.25, lower-half obstruction 0.20, and relative-depth contrast 0.15. Class hazard is a constant for each of the seven classes, highest for pothole and lowest for litter. Cut-points for urgency levels 1, 2, 3, and 4 were the 25th, 50th, and 75th percentiles of the index on the masked training images only. Those cut-points were then applied to the other splits. Illegal parking receives an index for routing and is marked for a person. The index does not issue a fine.",
    )
    add_p(
        doc,
        "After the formula was frozen, Fonseka and Weerasinghe labelled urgency by looking at the photograph. Each person labelled the same 64 masked validation photographs and a separate set of 75 training photographs. The two training sets do not share photographs. Test photographs were not labelled. The labels were not copied from the formula. A class-only logistic regression used only the class hazard. A second logistic regression used hazard, damage area, obstruction, and relative-depth contrast. Both were fit on the 150 training labels and scored only on the 64 validation labels, by quadratic weighted kappa against each person.",
    )

    add_h(doc, "4.4 Conformal review", level=2)
    add_p(
        doc,
        "Split conformal classification was applied to the saved ConvNeXt V2 classifier. The nonconformity score on the 445 calibration images was one minus the probability of the true class. The threshold was the upper quantile of those scores at a nominal 90 percent coverage. A test class entered the prediction set when its probability cleared that threshold. The intended operating rule was that a set with more than one class would go to a person. Illegal parking and urgency level 4 remain review cases for policy reasons, separate from this statistical rule.",
    )

    add_h(doc, "4.5 Duplicate candidates and the dashboard", level=2)
    add_p(
        doc,
        "Duplicate search was limited to images with filename GPS. DINOv2 embeddings were compared inside a local geographic neighbourhood. A pair of different groups was kept when the photographs belonged to the same class and either lay within 50 metres or had cosine similarity of at least 0.92 within 80 metres. The manifest has no capture time, so time could not enter the rule. The dashboard is a single web page. It shows the photograph, the class, the formula urgency, a human-review flag, and a map pin where GPS exists. It is not a mobile application and it does not write penalties.",
    )

    add_h(doc, "5. Results")
    add_h(doc, "5.1 Classification", level=2)
    add_p(
        doc,
        "Table 3 reports validation and test macro-F1. The test column is a single pass of the checkpoint chosen on validation. ViT-B/16 obtained the highest test macro-F1. SigLIP’s zero-shot validation score, before any task fine-tuning, was 0.386, which shows that the text prompts alone were not sufficient and that the fine-tuned score should not be described as zero-shot.",
    )
    add_table(doc, ["Model", "Owner", "Val. macro-F1", "Test macro-F1", "Test accuracy"], [
        ["Heuristic control", "Group", "—", "0.224", "0.409"],
        ["Logistic regression", "Fonseka", "0.406", "0.373", "—"],
        ["Random Forest", "Samarakoon", "0.498", "0.510", "0.841"],
        ["ConvNeXt V2", "Fonseka", "0.835", "0.762", "0.969"],
        ["DINOv2 (backbone frozen)", "Weerasinghe", "0.794", "0.783", "0.949"],
        ["SigLIP, zero-shot", "Wimalasiri", "0.386", "—", "—"],
        ["SigLIP, fine-tuned", "Wimalasiri", "0.769", "0.825", "0.955"],
        ["ViT-B/16", "Herath", "0.782", "0.858", "0.971"],
    ])
    add_p(doc, "Table 3. Classification on the frozen split. Primary metric: macro-F1. Test n = 447. A dash means that quantity was not part of that run.", italic=True, size=10)
    add_p(
        doc,
        "The neural models clear the Random Forest by a wide margin. Accuracy sits near 0.95 while macro-F1 is lower, which is the expected effect of rare classes. The gap between ConvNeXt validation macro-F1 (0.835) and test macro-F1 (0.762) is a reminder that the selected epoch is not an unbiased estimate of test performance. No paired significance test is reported, because per-image test predictions were not archived for every neural model.",
    )

    add_h(doc, "5.2 Segmentation", level=2)
    add_p(
        doc,
        "Table 4 uses only images with a human-checked mask. Damage IoU is the score used to keep a checkpoint. SegFormer-B2 had the highest validation damage IoU. On the 48 masked test images, DeepLabV3+ had a slightly higher damage IoU than SegFormer-B2. With only 48 test masks, that order should not be over-read.",
    )
    add_table(doc, ["Model", "Owner", "Val. damage IoU", "Test mIoU", "Test damage IoU"], [
        ["DeepLabV3+ ResNet-50", "Fonseka", "0.606", "0.691", "0.581"],
        ["YOLOv8n-seg", "Weerasinghe", "0.567", "0.558", "0.485"],
        ["SegFormer-B2", "Wimalasiri", "0.621", "0.667", "0.575"],
        ["SegMAN", "Designated primary", "—", "—", "Not trained"],
    ])
    add_p(doc, "Table 4. Binary damage segmentation. Masked train 324, validation 64, test 48.", italic=True, size=10)

    add_h(doc, "5.3 Geometry and formula urgency", level=2)
    add_p(
        doc,
        "Depth Anything V2 was run on all 484 masked images. Mean damage area was 0.357 of the image, mean lower-half obstruction was 0.332, and mean relative-depth contrast was 0.272. The formula index, with training-only cut-points, assigned the 484 images to urgency levels as in Table 5. The counts are nearly even because the cut-points are quartiles. They describe the index, not a census of how many streets are truly critical.",
    )
    add_table(doc, ["Urgency", "Meaning used in this study", "Images"], [
        ["1", "Lowest quartile of the training index", "116"],
        ["2", "Second quartile", "130"],
        ["3", "Third quartile", "119"],
        ["4", "Highest quartile", "119"],
    ])
    add_p(doc, "Table 5. Formula urgency on 484 masked images. Not human severity labels.", italic=True, size=10)

    add_h(doc, "5.4 Conformal sets and duplicate candidates", level=2)
    add_p(
        doc,
        "On ConvNeXt V2, the calibration quantile produced empirical test coverage of 0.975 against a nominal target of 0.900 (447 test images). The mean prediction-set size was 1.0, and the fraction of test images with a multi-class set was 0. The classifier placed almost all of its probability on one class, so the set never grew. Coverage above the nominal level is allowed. A review queue that depends only on set size is empty. That is a measured property of this model on this test pile, not a software failure. A later confidence cutoff, fit on calibration only, would be required before set-size conformal can be described as a working review filter.",
    )
    add_p(
        doc,
        "Duplicate search examined 1,318 images with coordinates and returned 252 pairs in different groups that met the distance or similarity rule. Pairs already inside one group identifier were not counted again. Without timestamps, a pair that is close in space and appearance may still be a later, distinct event.",
    )

    add_h(doc, "5.5 Urgency-label comparison", level=2)
    add_p(
        doc,
        "Fonseka and Weerasinghe returned complete sheets: 75 training labels each and the same 64 validation labels. Every label is 1, 2, 3, or 4. No test photograph was labelled. On the shared validation photographs the two people gave the same number on 32 of 64 images, an exact agreement of 0.500. Quadratic weighted kappa between them was 0.605. That is moderate agreement. Fonseka marked 31 of the 64 photographs as urgency 4. Weerasinghe marked 18. The formula, because it uses quartile cut-points, stays close to an even split.",
    )
    add_table(doc, ["Urgency", "Fonseka", "Weerasinghe", "Formula"], [
        ["1", "7", "16", "16"],
        ["2", "8", "11", "17"],
        ["3", "18", "19", "16"],
        ["4", "31", "18", "15"],
    ])
    add_p(doc, "Table 6. Urgency counts on the 64 shared validation photographs.", italic=True, size=10)
    add_p(
        doc,
        "Table 7 compares three scores with those labels. The formula was not trained on the labels. The class-only model and the four-feature model were trained on the 150 training labels only. Adding area, obstruction, and relative depth raised kappa by about 0.02 against Fonseka and by less than 0.01 against Weerasinghe. Both learned scores remain slight. The formula kappa is 0.090 against Fonseka and −0.028 against Weerasinghe. The people agree with each other more than either agrees with the formula or with the learned model. The dashboard still shows the formula urgency. These labels did not replace it.",
    )
    add_table(doc, ["Score on 64 validation photos", "vs Fonseka", "vs Weerasinghe"], [
        ["Formula urgency", "0.090", "−0.028"],
        ["Class-only model (hazard)", "0.084", "0.185"],
        ["Learned model (hazard, area, obstruction, depth)", "0.107", "0.187"],
    ])
    add_p(doc, "Table 7. Quadratic weighted kappa. Higher means closer agreement with that person’s labels.", italic=True, size=10)

    add_h(doc, "6. Discussion")
    add_p(
        doc,
        "The classification result supports a limited claim: on this frozen internal split, fine-tuned vision models rank issues more evenly across the seven classes than quality features or filename rules. The practical content of that claim is the macro-F1 table, not the accuracy column. Rare classes remain the risk. A model can be accurate on vandalism and litter and still be a poor guide for the 34 illegal-parking images or the 28 mixed-issue images.",
    )
    add_p(
        doc,
        "The segmentation result supports a second limited claim: with a few hundred checked masks, a transformer segmenter and DeepLabV3+ both localise damage better than the smallest YOLOv8 segmenter under this training budget. It does not support a claim that SegMAN is superior, because SegMAN was not trained. It also does not support a ranking that would survive a larger mask set. Forty-eight test masks can move a damage IoU by several points if a handful of images are difficult.",
    )
    add_p(
        doc,
        "The geometry index remains useful as an auditable score. An officer can see which term moved the urgency. The new labels show the limit of that score. Quartile bins force a near-even split, while one annotator marked almost half of the validation photographs as urgency 4. A model allowed to use area, obstruction, and relative depth did not close that gap. On this label set, the class hazard already carries almost all of the small agreement the learned model achieves, and that agreement is still weak.",
    )
    add_p(
        doc,
        "The conformal result is the clearest negative finding in the study. A method that is designed to withhold judgement did not withhold it, because the classifier was sharply peaked. High coverage with singleton sets means the statistical guarantee is being met in a trivial way. Policy review for illegal parking and for urgency level 4 still stands. Those flags come from the class and the index, not from conformal set size.",
    )

    add_h(doc, "7. Limitations")
    add_p(doc, "The following limits are part of the result, not footnotes to be removed in a later draft.")
    add_p(doc, "The images are mostly outside Sri Lanka, and littering coordinates come from one filename pattern. Internal macro-F1 is not an estimate of performance on local streets.")
    add_p(doc, "Human urgency labels cover 150 training photographs and 64 shared validation photographs from two people. The test photographs were not labelled. The dashboard still uses the formula index.")
    add_p(doc, "SegMAN was not trained. SegFormer-B2 is the trained transformer segmentation model.")
    add_p(doc, "Checked masks cover 484 images, not the full modelling set.")
    add_p(doc, "Relative depth is not a surveyed depth. No centimetre measurement is claimed.")
    add_p(doc, "Conformal set size did not create a review queue.")
    add_p(doc, "Duplicate candidates do not use time, and they were not confirmed by a person as the same incident.")
    add_p(doc, "No before-and-after repair pairs were collected, so resolved, partial, and unresolved repair states were not measured.")
    add_p(doc, "No paired statistical test between classifiers is reported.")
    add_p(doc, "Illegal-parking outputs are not fines. A person must review them.")

    add_h(doc, "8. Conclusion")
    add_p(
        doc,
        "UrbanRepair360 shows that a leakage-controlled seven-class benchmark, a small human-checked mask set, a relative geometry index, and a conformal audit can be built on one municipal image collection. ViT-B/16 reached a test macro-F1 of 0.858. Among trained segmenters, validation favoured SegFormer-B2 and the small masked test favoured DeepLabV3+. The urgency index is reproducible and does not pretend to be metric depth. Against two sets of human labels it does not rank urgency the way those people did, and a learned head on the same features does not fix that. The conformal layer, as run, does not yet send uncertain class sets to a person. The study does not claim a SegMAN result, a Sri Lankan external score, or a repair-verification score. Those sections stay open until the missing evidence exists.",
    )

    add_h(doc, "References")
    refs = [
        "ProgrammerRDai, “Road Issues Detection Dataset,” Kaggle.",
        "N. Ravi et al., “SAM 2: Segment Anything in Images and Videos,” arXiv:2408.00714, 2024.",
        "L. Yang et al., “Depth Anything V2,” arXiv:2406.09414, 2024.",
        "Y. Fu, M. Lou, and Y. Yu, “SegMAN: Omni-scale Context Modeling with State Space Models and Local Attention for Semantic Segmentation,” Proc. CVPR, 2025.",
        "A. Dosovitskiy et al., “An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale,” Proc. ICLR, 2021. ViT.",
        "M. Oquab et al., “DINOv2: Learning Robust Visual Features without Supervision,” arXiv:2304.07193, 2023.",
        "X. Zhai et al., “Sigmoid Loss for Language Image Pre-Training,” Proc. ICCV, 2023. SigLIP.",
        "S. Woo et al., “ConvNeXt V2: Co-designing and Scaling ConvNets with Masked Autoencoders,” Proc. CVPR, 2023.",
        "E. Xie et al., “SegFormer: Simple and Efficient Design for Semantic Segmentation with Transformers,” Proc. NeurIPS, 2021.",
        "L.-C. Chen et al., “Encoder-Decoder with Atrous Separable Convolution for Semantic Image Segmentation,” Proc. ECCV, 2018. DeepLabV3+.",
        "G. Jocher, A. Chaurasia, and J. Qiu, “Ultralytics YOLO,” 2023. YOLOv8-seg.",
        "V. Vovk, A. Gammerman, and G. Shafer, Algorithmic Learning in a Random World. Springer, 2005. Conformal prediction.",
    ]
    for i, ref in enumerate(refs, start=1):
        add_p(doc, f"[{i}] {ref}", size=11, space_after=4)

    add_h(doc, "Appendix. What each person can defend")
    add_p(doc, "Samarakoon explains the photo-check measurements, the Random Forest benchmark, the formula urgency index, the web dashboard, and the decision to freeze the split. Fonseka explains logistic regression, ConvNeXt V2, DeepLabV3+, and one urgency-label sheet. Weerasinghe explains grouping and cleaning, DINOv2, YOLOv8-seg, the duplicate rule, and the other urgency-label sheet. Wimalasiri explains letterbox preparation, both SigLIP scores, SegFormer-B2, and the conformal calculation. Herath explains the class taxonomy, ViT-B/16, and Depth Anything V2. The four neural training runs were executed from one Colab account so that masking could continue in parallel. Each model above remains that member’s model to explain.")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    doc.save(COPY)
    print(OUT)
    print(COPY)


if __name__ == "__main__":
    main()
