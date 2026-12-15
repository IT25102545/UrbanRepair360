"""Build the UrbanRepair360 final research presentation."""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt, Emu

OUT = Path(r"d:\PROJECTS\AIML NEW\reports\UrbanRepair360_Final_Presentation.pptx")
COPY = Path(r"C:\Users\User\Downloads\UrbanRepair360_Final_Presentation.pptx")

INK = RGBColor(0x14, 0x18, 0x1D)
TEAL = RGBColor(0x0F, 0x5F, 0x5A)
MUTED = RGBColor(0x5D, 0x68, 0x72)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = RGBColor(0xE8, 0xEE, 0xF1)
CARD = RGBColor(0xF7, 0xF9, 0xFA)
ACCENT = RGBColor(0xC4, 0xA1, 0x5A)


def set_run(run, size=18, bold=False, color=INK, font="Calibri"):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_text(tf, text, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT, space_after=6):
    p = tf.paragraphs[0] if not tf.paragraphs[0].text else tf.add_paragraph()
    if not tf.paragraphs[0].text and p is tf.paragraphs[0]:
        pass
    else:
        if tf.paragraphs[0].text == "" and len(tf.paragraphs) == 1:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
    p.text = text
    p.alignment = align
    p.space_after = Pt(space_after)
    for run in p.runs:
        set_run(run, size=size, bold=bold, color=color)
    return p


def write_box(shape, lines, size=16, bold=False, color=INK):
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    first = True
    for line in lines:
        if first:
            p = tf.paragraphs[0]
            first = False
        else:
            p = tf.add_paragraph()
        if isinstance(line, tuple):
            text, b, s, c = line
            p.text = text
            set_run(p.runs[0], size=s, bold=b, color=c)
        else:
            p.text = line
            set_run(p.runs[0], size=size, bold=bold, color=color)
        p.space_after = Pt(4)


def fill(shape, color):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()


def banner(slide, title):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.9))
    fill(bar, TEAL)
    box = slide.shapes.add_textbox(Inches(0.5), Inches(0.22), Inches(12.2), Inches(0.55))
    tf = box.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.text = title
    set_run(p.runs[0], size=26, bold=True, color=WHITE, font="Calibri")


def bullets(slide, left, top, width, height, items, size=17):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.clear()
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item
        p.level = 0
        p.space_after = Pt(8)
        set_run(p.runs[0], size=size, color=INK)
    return box


def add_table(slide, left, top, width, rows, col_w=None):
    n_rows = len(rows)
    n_cols = len(rows[0])
    table_shape = slide.shapes.add_table(n_rows, n_cols, left, top, width, Inches(0.38 * n_rows))
    table = table_shape.table
    if col_w:
        for i, w in enumerate(col_w):
            table.columns[i].width = w
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = table.cell(r, c)
            cell.text = str(val)
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    set_run(run, size=12, bold=(r == 0), color=WHITE if r == 0 else INK)
            if r == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = TEAL
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = CARD if r % 2 else WHITE
    return table_shape


def new_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # 1 Title
    s = new_slide(prs)
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    fill(bg, LIGHT)
    panel = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.35), prs.slide_height)
    fill(panel, TEAL)
    box = s.shapes.add_textbox(Inches(0.9), Inches(1.7), Inches(11.5), Inches(4.5))
    tf = box.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.text = "Group 23"
    set_run(p.runs[0], size=18, bold=True, color=TEAL)
    p = tf.add_paragraph()
    p.text = "UrbanRepair360"
    set_run(p.runs[0], size=48, bold=True, color=INK, font="Calibri")
    p.space_before = Pt(8)
    p = tf.add_paragraph()
    p.text = "A grouped-split study of municipal issue classification,\nsegmentation, relative geometry, and review safety"
    set_run(p.runs[0], size=20, color=MUTED)
    p.space_before = Pt(14)
    p = tf.add_paragraph()
    p.text = "Final research presentation  ·  4 October 2026"
    set_run(p.runs[0], size=16, color=MUTED)
    p.space_before = Pt(18)

    # 2 Team
    s = new_slide(prs)
    banner(s, "Team and ownership")
    add_table(
        s,
        Inches(0.7),
        Inches(1.4),
        Inches(12),
        [
            ["Member", "ID", "Owns / explains"],
            ["Samarakoon S.M.S.T.", "IT25102545", "Photo checks, Random Forest, urgency formula, dashboard"],
            ["Fonseka D. V. A. N.", "IT25102546", "GPS, logistic regression, ConvNeXt V2, DeepLabV3+"],
            ["Weerasinghe R. A.", "IT25102547", "Grouping/cleaning, DINOv2, YOLOv8-seg, duplicates"],
            ["Wimalasiri K. T. M.", "IT25102543", "Letterbox, SigLIP, SegFormer-B2, conformal safety"],
            ["Herath H. M. S. S.", "IT25102548", "Class taxonomy, ViT, Depth Anything V2"],
        ],
        col_w=[Inches(3.2), Inches(1.8), Inches(7.0)],
    )

    # 3 Problem
    s = new_slide(prs)
    banner(s, "Problem")
    bullets(
        s,
        Inches(0.8),
        Inches(1.4),
        Inches(11.5),
        Inches(5),
        [
            "A city gets a street photo. Naming the class is only step one.",
            "The system also needs: damage area, urgency, and when a person must review.",
            "Illegal parking must never trigger an automatic fine.",
            "Monocular depth is a relative cue, not a centimetre measurement.",
            "Our aim: a leakage-controlled pipeline from photo → class → mask → geometry → urgency → review.",
        ],
        size=20,
    )

    # 4 RQs
    s = new_slide(prs)
    banner(s, "Research questions")
    bullets(
        s,
        Inches(0.8),
        Inches(1.3),
        Inches(11.5),
        Inches(5.5),
        [
            "RQ1. How far do vision models lift macro-F1 above Random Forest and a heuristic?",
            "RQ2. How do DeepLabV3+, YOLOv8-seg, and SegFormer-B2 compare on damage IoU?",
            "RQ3. Can relative depth + area + obstruction make a 1–4 urgency index?",
            "RQ4. Does conformal prediction create a useful human-review queue?",
            "RQ5. Does a learned urgency head beat class-only hazard on human labels?",
            "Open: Sri Lankan external test and before/after repair pairs.",
        ],
        size=18,
    )

    # 5 Data
    s = new_slide(prs)
    banner(s, "Data after Phase 1")
    add_table(
        s,
        Inches(0.7),
        Inches(1.3),
        Inches(7.2),
        [
            ["Stage", "Count"],
            ["Kaggle download", "9,660"],
            ["Dropped (junk / copies)", "5,208"],
            ["Official modelling set", "4,452"],
            ["Train", "2,893"],
            ["Validation", "667"],
            ["Calibration", "445"],
            ["Test", "447"],
        ],
        col_w=[Inches(4.2), Inches(3.0)],
    )
    bullets(
        s,
        Inches(8.2),
        Inches(1.4),
        Inches(4.5),
        Inches(5),
        [
            "Grouped split, seed 42",
            "Leakage = 0",
            "Primary metric: macro-F1",
            "GPS only on litter filenames (1,318)",
            "No GPS imputation",
            "CSV: artifacts/splits/split_manifest.csv",
        ],
        size=16,
    )

    # 6 Pipeline
    s = new_slide(prs)
    banner(s, "Method pipeline")
    steps = [
        ("1", "Audit +\ngrouped split"),
        ("2", "Classify\n7 classes"),
        ("3", "SAM 2 +\nhuman masks"),
        ("4", "Segment +\ndepth"),
        ("5", "Urgency +\nconformal"),
        ("6", "Dashboard +\nreview"),
    ]
    for i, (num, label) in enumerate(steps):
        x = 0.55 + i * 2.1
        card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(2.4), Inches(1.9), Inches(2.4))
        fill(card, WHITE)
        card.line.color.rgb = TEAL
        tf = card.text_frame
        tf.clear()
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = num
        p.alignment = PP_ALIGN.CENTER
        set_run(p.runs[0], size=28, bold=True, color=TEAL)
        p = tf.add_paragraph()
        p.text = label
        p.alignment = PP_ALIGN.CENTER
        set_run(p.runs[0], size=14, color=INK)

    # 7 Classification
    s = new_slide(prs)
    banner(s, "Results — classification (test n = 447)")
    add_table(
        s,
        Inches(0.6),
        Inches(1.25),
        Inches(12.1),
        [
            ["Model", "Owner", "Val macro-F1", "Test macro-F1"],
            ["Heuristic", "Group", "—", "0.224"],
            ["Logistic regression", "Fonseka", "0.406", "0.373"],
            ["Random Forest", "Samarakoon", "0.498", "0.510"],
            ["ConvNeXt V2", "Fonseka", "0.835", "0.762"],
            ["DINOv2 (frozen)", "Weerasinghe", "0.794", "0.783"],
            ["SigLIP fine-tuned", "Wimalasiri", "0.769", "0.825"],
            ["ViT-B/16", "Herath", "0.782", "0.858"],
        ],
        col_w=[Inches(3.3), Inches(2.8), Inches(3.0), Inches(3.0)],
    )
    note = s.shapes.add_textbox(Inches(0.7), Inches(6.5), Inches(12), Inches(0.5))
    tf = note.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.text = "Primary metric is macro-F1. Accuracy looks higher because litter and vandalism are common."
    set_run(p.runs[0], size=14, color=MUTED)

    # 8 Segmentation
    s = new_slide(prs)
    banner(s, "Results — segmentation (484 human-checked masks)")
    add_table(
        s,
        Inches(0.7),
        Inches(1.4),
        Inches(11.8),
        [
            ["Model", "Val damage IoU", "Test mIoU", "Test damage IoU"],
            ["DeepLabV3+ ResNet-50", "0.606", "0.691", "0.581"],
            ["YOLOv8n-seg", "0.567", "0.558", "0.485"],
            ["SegFormer-B2", "0.621", "0.667", "0.575"],
            ["SegMAN (planned primary)", "—", "—", "Not trained"],
        ],
        col_w=[Inches(3.8), Inches(2.6), Inches(2.6), Inches(2.8)],
    )
    bullets(
        s,
        Inches(0.8),
        Inches(4.8),
        Inches(11.5),
        Inches(2),
        [
            "Binary damage vs background. Train 324 / val 64 / test 48.",
            "SegFormer won validation. DeepLab slightly higher on the small test set.",
        ],
        size=17,
    )

    # 9 Depth + urgency formula
    s = new_slide(prs)
    banner(s, "Geometry and formula urgency")
    bullets(
        s,
        Inches(0.7),
        Inches(1.3),
        Inches(6.2),
        Inches(5),
        [
            "Depth Anything V2 Small on 484 masked photos",
            "Mean damage area 0.357",
            "Mean obstruction 0.332",
            "Mean relative depth contrast 0.272",
            "Impact = 0.40 hazard + 0.25 area + 0.20 obstruction + 0.15 depth contrast",
            "Urgency bins from train quantiles only",
            "Not centimetres. No automatic fine.",
        ],
        size=17,
    )
    add_table(
        s,
        Inches(7.2),
        Inches(1.5),
        Inches(5.3),
        [
            ["Urgency", "Images / 484"],
            ["1", "116"],
            ["2", "130"],
            ["3", "119"],
            ["4", "119"],
        ],
        col_w=[Inches(2.5), Inches(2.8)],
    )

    # 10 Human urgency
    s = new_slide(prs)
    banner(s, "Human urgency labels (RQ5)")
    bullets(
        s,
        Inches(0.7),
        Inches(1.2),
        Inches(12),
        Inches(1.6),
        [
            "Fonseka + Weerasinghe: 75 train labels each, same 64 val photos. No test labels.",
            "Exact agreement 50%. Quadratic weighted kappa between people = 0.605.",
        ],
        size=17,
    )
    add_table(
        s,
        Inches(0.7),
        Inches(3.0),
        Inches(12),
        [
            ["Score on 64 val photos", "vs Fonseka", "vs Weerasinghe"],
            ["Formula urgency", "0.090", "−0.028"],
            ["Class-only model", "0.084", "0.185"],
            ["Learned head (area + depth)", "0.107", "0.187"],
        ],
        col_w=[Inches(5.0), Inches(3.5), Inches(3.5)],
    )
    note = s.shapes.add_textbox(Inches(0.7), Inches(6.3), Inches(12), Inches(0.6))
    tf = note.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.text = "People agree with each other more than with the formula or the learned head. Dashboard still uses the formula."
    set_run(p.runs[0], size=15, color=MUTED)

    # 11 Conformal + duplicates
    s = new_slide(prs)
    banner(s, "Safety and duplicates")
    left = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(1.4), Inches(5.9), Inches(4.8))
    fill(left, WHITE)
    left.line.color.rgb = TEAL
    write_box(
        left,
        [
            ("Conformal (ConvNeXt V2)", True, 20, TEAL),
            ("Target coverage 0.90", False, 16, INK),
            ("Empirical coverage 0.975", False, 16, INK),
            ("Mean set size 1.0", False, 16, INK),
            ("Human review rate 0.0", False, 16, INK),
            ("Finding: model was too peaked, so set size never grew.", False, 15, MUTED),
        ],
    )
    right = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.8), Inches(1.4), Inches(5.9), Inches(4.8))
    fill(right, WHITE)
    right.line.color.rgb = TEAL
    write_box(
        right,
        [
            ("Duplicate candidates", True, 20, TEAL),
            ("GPS images: 1,318 (litter only)", False, 16, INK),
            ("Candidate pairs: 252", False, 16, INK),
            ("Rule: same class, different group,", False, 16, INK),
            ("≤50 m or cosine ≥0.92 within 80 m", False, 16, INK),
            ("No time column in the manifest", False, 15, MUTED),
        ],
    )

    # 12 Dashboard
    s = new_slide(prs)
    banner(s, "Dashboard and mobile demo")
    bullets(
        s,
        Inches(0.8),
        Inches(1.4),
        Inches(11.5),
        Inches(5),
        [
            "Web dashboard (Samarakoon): photo, class, formula urgency, review flag, map.",
            "Filters for split and the seven classes. Photo lightbox.",
            "Needs a person = urgency 4 or illegal parking.",
            "Mobile web demo can detect a photo and send it into the dashboard queue.",
            "On-device detect is a preview. Research scores stay with the Colab models.",
            "Demo only. The report and metrics are the lecturer evidence.",
        ],
        size=18,
    )

    # 13 Limits
    s = new_slide(prs)
    banner(s, "Limitations (say these honestly)")
    bullets(
        s,
        Inches(0.8),
        Inches(1.3),
        Inches(11.5),
        Inches(5.5),
        [
            "No Sri Lankan external test set yet.",
            "No before/after repair pairs → no repair-verification score.",
            "SegMAN was designated primary but not trained (SegFormer-B2 used).",
            "484 human masks, not 1,500+.",
            "Fusion urgency is a formula; learned head did not clearly beat class-only.",
            "Conformal set size did not create a review queue.",
            "GPS pins are mostly litter filenames, often outside Sri Lanka.",
        ],
        size=18,
    )

    # 14 Conclusion
    s = new_slide(prs)
    banner(s, "Conclusion")
    bullets(
        s,
        Inches(0.8),
        Inches(1.3),
        Inches(11.5),
        Inches(5.5),
        [
            "Built a leakage-controlled 7-class municipal pipeline on 4,452 images.",
            "Best classifier: ViT-B/16 test macro-F1 0.858.",
            "Best validation segmenter: SegFormer-B2 damage IoU 0.621.",
            "Urgency, conformal, duplicates, and dashboard close the loop.",
            "Human urgency labels show people agree more with each other than with the formula.",
            "Future work: Sri Lankan external test, repair pairs, SegMAN, better review rule.",
        ],
        size=18,
    )

    # 15 Thank you
    s = new_slide(prs)
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    fill(bg, TEAL)
    box = s.shapes.add_textbox(Inches(0.8), Inches(2.3), Inches(11.7), Inches(3))
    tf = box.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.text = "Thank you"
    p.alignment = PP_ALIGN.CENTER
    set_run(p.runs[0], size=48, bold=True, color=WHITE)
    p = tf.add_paragraph()
    p.text = "Group 23  ·  UrbanRepair360"
    p.alignment = PP_ALIGN.CENTER
    set_run(p.runs[0], size=22, color=WHITE)
    p.space_before = Pt(12)
    p = tf.add_paragraph()
    p.text = "Questions welcome"
    p.alignment = PP_ALIGN.CENTER
    set_run(p.runs[0], size=18, color=RGBColor(0xD7, 0xE8, 0xE5))
    p.space_before = Pt(10)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    prs.save(COPY)
    print(OUT)
    print(COPY)
    print("slides", len(prs.slides))


if __name__ == "__main__":
    main()
