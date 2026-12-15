"""Build one zip per member: code, notebooks, results, and a plain-English work file."""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(r"d:\PROJECTS\AIML NEW")
OUT_DIR = ROOT / "reports" / "member_packs"
DOWNLOADS = Path(r"C:\Users\User\Downloads\UrbanRepair360_member_packs")
NB = ROOT / "notebooks" / "members"


def font(run, size=12, bold=False, italic=False, color=None):
    run.font.name = "Calibri"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_p(doc, text, size=12, bold=False, italic=False, center=False, after=6, before=0):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    p.paragraph_format.line_spacing = 1.15
    p.alignment = 1 if center else 0
    run = p.add_run(text)
    font(run, size=size, bold=bold, italic=italic)
    return p


def add_h(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    for run in p.runs:
        font(run, size=16 if level == 1 else 13, bold=True, color=(0x1C, 0x24, 0x30))
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    return p


def add_bullets(doc, lines):
    for line in lines:
        p = doc.add_paragraph(style="List Bullet")
        p.clear()
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(line)
        font(run, size=12)


def shade(cell):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = tcPr.makeelement(qn("w:shd"), {qn("w:fill"): "1C2430", qn("w:val"): "clear"})
    tcPr.append(shd)


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(header)
        font(run, size=10, bold=True, color=(255, 255, 255))
        shade(cell)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = table.rows[r + 1].cells[c]
            cell.text = ""
            run = cell.paragraphs[0].add_run(str(value))
            font(run, size=10)
    doc.add_paragraph()
    return table


def new_doc():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(1.8)
    section.bottom_margin = Cm(1.8)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)
    footer = section.footer.paragraphs[0]
    footer.alignment = 1
    run = footer.add_run("Group 23  ·  UrbanRepair360  ·  Personal work file  ·  4 October 2026")
    font(run, size=9, color=(0x5C, 0x67, 0x70))
    return doc


def cover(doc, name, sid, role):
    add_p(doc, "Group 23", size=12, center=True, after=2)
    add_p(doc, "UrbanRepair360", size=22, bold=True, center=True, after=2)
    add_p(doc, "Personal work file", size=14, center=True, after=8)
    add_p(doc, name, size=16, bold=True, center=True, after=2)
    add_p(doc, sid, size=13, center=True, after=6)
    add_p(doc, role, size=12, italic=True, center=True, after=8)
    add_p(
        doc,
        "This file explains your own work in plain English. Open it before the viva. The scores below are already saved. Do not train the models again.",
        center=True,
        after=8,
    )


def shared_project(doc):
    add_h(doc, "1. The project in plain words")
    add_p(doc, "UrbanRepair360 looks at one street photo and names the problem.")
    add_p(doc, "The seven names are:")
    add_bullets(doc, [
        "littering / garbage",
        "vandalism",
        "broken road sign",
        "damaged road",
        "illegal parking",
        "mixed issues",
        "pothole",
    ])
    add_p(doc, "A class name is only the first step. The project also paints the damaged area, reads a relative depth cue, and gives an urgency level from 1 to 4. A web page shows the photo, the class name, the urgency, and a map pin when a map pin exists.")
    add_p(doc, "The project does not send a parking fine. A person must check illegal parking and any high-risk case.")
    add_h(doc, "2. The photos", level=2)
    add_table(doc, ["Fact", "Number"], [
        ["Photos in the download", "9,660"],
        ["Photos kept for scores", "4,452"],
        ["Photos removed as junk or copies", "5,208"],
        ["Train (fit the model)", "2,893"],
        ["Validation (pick the saved round)", "667"],
        ["Calibration (safety threshold only)", "445"],
        ["Test (score one time)", "447"],
        ["Checked damage masks", "484"],
        ["Photos with GPS in the file name", "1,318, all litter"],
    ])
    add_p(doc, "The split uses seed 42. Photos that look like copies share one group id and stay in the same pile. The split file is frozen. Do not make a new split.")
    add_p(doc, "GPS exists in litter file names only. The other six classes have no GPS. The project does not invent missing GPS.")
    add_h(doc, "3. Words to use", level=2)
    add_table(doc, ["Word", "Plain meaning"], [
        ["Macro-F1", "The main class score. It averages the seven class scores. A rare class counts the same as a common class."],
        ["Accuracy", "How many photos got the right name. This number can look high because litter and vandalism are common. Quote macro-F1 first."],
        ["Damage IoU", "The main mask score. It measures overlap between the painted damage and the checked damage."],
        ["mIoU", "The average of the damage overlap and the background overlap."],
        ["Validation", "The pile used to choose the saved training round."],
        ["Test", "The pile scored one time at the end. It was not used to choose the saved round."],
        ["Relative depth", "A cue inside one photo. It is not a depth in centimetres."],
    ])


def group_table(doc):
    add_h(doc, "4. Who explains which model")
    add_p(doc, "Each person explains the models in this table. Learn your own rows well.")
    add_table(doc, ["Person", "ID", "What to explain"], [
        ["Samarakoon S.M.S.T.", "IT25102545", "Photo checks, Random Forest, urgency formula, web page"],
        ["Fonseka D. V. A. N.", "IT25102546", "GPS from file names, logistic regression, ConvNeXt V2, DeepLabV3+"],
        ["Weerasinghe R. A.", "IT25102547", "Grouping and cleaning, DINOv2, YOLOv8-seg, duplicate pairs"],
        ["Wimalasiri K. T. M.", "IT25102543", "Square resize, SigLIP, SegFormer-B2, safety sets"],
        ["Herath H. M. S. S.", "IT25102548", "Class names, ViT, Depth Anything V2"],
    ])


def rules(doc):
    add_h(doc, "5. Rules for the viva")
    add_bullets(doc, [
        "Say the test already ran one time. Do not run it again to chase a higher score.",
        "Say the split is frozen. Seed 42. Group id stops a copy from sitting in train and test.",
        "Quote macro-F1 for a class model. Quote damage IoU for a mask model.",
        "Say illegal parking needs a person. The system does not write a fine.",
        "Say depth is a relative cue inside one photo.",
        "Say the urgency on the web page comes from a fixed formula.",
        "Say human urgency labels are still being collected. Do not invent a kappa score.",
        "Say SegMAN was the planned mask model. SegMAN was not trained. SegFormer-B2 was trained.",
        "Say there is no Sri Lankan test set yet.",
        "Say there are no before-and-after repair pairs yet.",
        "The trained weight files are large. They stay on the project computer. This zip has the notebooks, the code, and the score files.",
    ])


def zip_map(doc, rows):
    add_h(doc, "6. Files in this zip")
    add_p(doc, "Unzip the folder. Then open the files in this order.")
    add_table(doc, ["Folder", "What is inside"], rows)


def qa(doc, pairs):
    add_h(doc, "7. If someone asks")
    for q, a in pairs:
        add_p(doc, q, bold=True, after=2)
        add_p(doc, a)


def save_doc(doc, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)


def doc_samarakoon(path: Path):
    doc = new_doc()
    cover(doc, "Samarakoon S.M.S.T.", "IT25102545", "Photo checks, Random Forest, urgency formula, and the web page")
    shared_project(doc)
    group_table(doc)
    rules(doc)
    add_h(doc, "8. Your four jobs")
    add_p(doc, "You are the group lead. You also own four technical parts. Learn these four. The other members own the other models.")
    add_bullets(doc, [
        "Job A. Check each photo: fingerprint, blur, darkness, and painted boxes.",
        "Job B. Explain the Random Forest class model.",
        "Job C. Explain the urgency formula that the web page uses.",
        "Job D. Explain the web dashboard.",
    ])

    add_h(doc, "9. Job A — photo checks")
    add_p(doc, "Open 01_code/hashes.py and 01_code/quality.py.")
    add_p(doc, "hashes.py gives every photo two fingerprints.")
    add_bullets(doc, [
        "sha256_file reads the file byte by byte and returns an exact fingerprint. Two files with the same fingerprint are the same file.",
        "dhash64 shrinks the photo and compares neighbouring pixels. Similar photos get a similar fingerprint.",
        "phash64 uses a frequency pattern. It catches copies that the difference fingerprint can miss.",
    ])
    add_p(doc, "quality.py measures the photo. It does not name the class.")
    add_bullets(doc, [
        "laplacian_var measures blur. A sharp photo has a higher number.",
        "overlay_score looks for red and cyan boxes burned into the pixels. Those boxes come from a parking-detector screen.",
        "content_fraction measures how much of the photo is real content. Black, white, and grey canvas count as empty.",
        "mosaic_border_score looks for grey wedges left by collage edits.",
        "license_flag reads the file name for Street View, stock, or screenshot words.",
        "drop_reason_from_metrics returns a reason to remove a bad photo: unreadable, too small, blank black, blank white, or destroyed collage.",
        "quality_tier labels a kept photo as clean, augmented, watermarked, or severe artifact.",
    ])
    add_p(doc, "What happened. The download had 9,660 photos. After these checks and the grouping step, 4,452 photos stayed for scores. 5,208 photos were removed. The kept set has 1,743 clean photos, 1,528 severe-artifact photos, 1,177 augmented photos, and 4 watermarked photos.")

    add_h(doc, "10. Job B — Random Forest")
    add_p(doc, "This is your class model. You explain it in the classification section.")
    add_p(doc, "Open 01_code/weerasinghe_forest.py and 01_code/run_weerasinghe_forest.py. The file name contains another member name because the script was saved in that folder. In this group, you explain this model. Weerasinghe explains DINOv2.")
    add_p(doc, "The forest does not look at the raw photo. It looks at seven simple numbers:")
    add_bullets(doc, [
        "brightness_mean — how light the photo is",
        "dark_frac — how much of the photo is dark",
        "laplacian_var — how blurry the photo is",
        "content_frac — how much real content is in the photo",
        "overlay_score and overlay_flag — painted detector boxes",
        "gps_missing — yes or no. The raw latitude and longitude are not used.",
    ])
    add_p(doc, "The code tries a decision tree and a random forest. It picks the winner on the 667 validation photos by macro-F1. The winner is H_gridsearch_rf_3fold. The 447 test photos were scored one time.")
    add_table(doc, ["Score", "Validation", "Test"], [
        ["Macro-F1", "0.498", "0.510"],
        ["Accuracy", "0.852", "0.841"],
    ])
    add_p(doc, "Test score by class. Support is the number of test photos in that class.", italic=True)
    add_table(doc, ["Class", "Test F1", "Test photos"], [
        ["Littering / garbage", "1.000", "132"],
        ["Vandalism", "0.843", "182"],
        ["Broken road sign", "0.770", "68"],
        ["Pothole", "0.620", "48"],
        ["Damaged road", "0.333", "10"],
        ["Illegal parking", "0.000", "4"],
        ["Mixed issues", "0.000", "3"],
    ])
    add_p(doc, "Say this about the litter score. Every litter photo has GPS in the file name. The other classes do not. The forest can see gps_missing. That clue comes from the file name. It is a fair thing to report. It is also a limit. The litter score of 1.000 is partly that clue.")
    add_p(doc, "A simple rule model scored 0.224 macro-F1 on the same test photos. Logistic regression scored 0.373. Your forest scored 0.510. The four photo models scored from 0.762 to 0.858. Your forest is the strong simple baseline. The photo models are higher because they see the picture, not only seven numbers.")
    add_p(doc, "The saved files are in 03_results/weerasinghe_forest. result.json holds the scores. test_predictions.csv holds one row per test photo.")

    add_h(doc, "11. Job C — urgency formula")
    add_p(doc, "Open 02_notebooks/11_fusion_impact_index.ipynb. This notebook does not train a neural model. It adds four numbers into one score. The web page uses this score.")
    add_p(doc, "The score uses 484 photos that have a checked mask.")
    add_p(doc, "Impact = 0.40 × class hazard + 0.25 × damage area + 0.20 × lower-half obstruction + 0.15 × relative depth contrast.")
    add_table(doc, ["Class", "Hazard number"], [
        ["Pothole", "1.00"],
        ["Damaged road", "0.90"],
        ["Mixed issues", "0.85"],
        ["Broken road sign", "0.70"],
        ["Illegal parking", "0.55"],
        ["Vandalism", "0.50"],
        ["Littering / garbage", "0.35"],
    ])
    add_p(doc, "The cut points come from the masked training photos only: 0.284, 0.467, and 0.606. A score below 0.284 is urgency 1. A score above 0.606 is urgency 4.")
    add_table(doc, ["Urgency", "Photos out of 484"], [
        ["1", "116"],
        ["2", "130"],
        ["3", "119"],
        ["4", "119"],
    ])
    add_p(doc, "The counts are almost even because the cut points are quartiles. Say that. These counts are not a census of real streets.")
    add_p(doc, "Illegal parking still gets a score, and it is marked for a person. auto_fine stays false.")
    add_p(doc, "Fonseka and Weerasinghe labelled urgency by looking at photos. The dashboard still uses this formula. The human labels are for the research comparison only.")
    add_p(doc, "The saved files are in 03_results/fusion_impact. summary.json holds the cut points and the counts. impact_index.csv holds one row per masked photo.")

    add_h(doc, "12. Job D — web page")
    add_p(doc, "Open 02_notebooks/14_samarakoon_dashboard.ipynb. This notebook builds a web page. It is not a phone app. The finished page is 03_results/dashboard_samarakoon/index.html.")
    add_p(doc, "The page shows the photo, the class name, the formula urgency, a review flag, a priority list, and a map. On a wide screen the map sits on the left and the table sits on the right.")
    add_p(doc, "Map pins exist only where the file name has GPS. That is the litter class. The page does not invent pins for the other classes.")
    add_p(doc, "The urgency on the page is the formula urgency. Human labels do not change this page.")
    add_p(doc, "If the map says access blocked, the page was opened by a double-click. Map tiles need a normal web address such as http://127.0.0.1:8780/artifacts/metrics/dashboard_samarakoon/index.html.")

    zip_map(doc, [
        ["01_code", "hashes.py, quality.py, and the Random Forest scripts"],
        ["02_notebooks", "11_fusion_impact_index.ipynb and 14_samarakoon_dashboard.ipynb"],
        ["03_results/weerasinghe_forest", "Random Forest scores and test rows"],
        ["03_results/fusion_impact", "Urgency formula scores"],
        ["03_results/dashboard_samarakoon", "The web page, index.html"],
    ])
    qa(doc, [
        ("What did you do?", "I checked photo quality, I explain the Random Forest baseline, I built the urgency formula, and I own the web dashboard."),
        ("Why is the forest file name different?", "The script folder kept an old name. In this group I explain the Random Forest. Weerasinghe explains DINOv2."),
        ("Did the forest see the picture?", "No. It saw seven measurements: brightness, darkness, blur, content, overlay, and whether GPS is missing."),
        ("Is the urgency a trained model?", "No. It is a fixed weighted sum. The cut points were taken from the training masks only."),
        ("Does the page send a fine?", "No. Illegal parking is marked for a person. The fine flag stays off."),
    ])
    save_doc(doc, path)


def doc_fonseka(path: Path):
    doc = new_doc()
    cover(doc, "Fonseka D. V. A. N.", "IT25102546", "GPS, logistic regression, ConvNeXt V2, and DeepLabV3+")
    shared_project(doc)
    group_table(doc)
    rules(doc)
    add_h(doc, "8. Your four jobs")
    add_bullets(doc, [
        "Job A. Read GPS from a file name, and leave the GPS empty when the name has none.",
        "Job B. Explain logistic regression on simple photo measurements.",
        "Job C. Explain ConvNeXt V2, your main class model.",
        "Job D. Explain DeepLabV3+, your damage-mask model.",
    ])

    add_h(doc, "9. Job A — GPS")
    add_p(doc, "Open 01_code/gps.py. The function parse_gps_from_name looks for a pattern like 25-7103775--80-2610199. That pattern becomes latitude 25.7103775 and longitude -80.2610199.")
    add_p(doc, "If the file name has no pattern, the function returns empty. It does not fill a missing pin with an average. 1,318 litter photos have this pattern. The other six classes have zero GPS photos.")
    add_p(doc, "audit.py walks the folders, opens each photo, and stores the GPS result with the quality measurements. You can say you owned the missing-GPS rule.")

    add_h(doc, "10. Job B — logistic regression")
    add_p(doc, "Open 01_code/fonseka_logreg.py and 01_code/run_fonseka_logreg.py. This model does not look at the raw photo. It looks at brightness, dark fraction, blur, content fraction, overlay, and gps_missing. It does not use raw latitude, longitude, width, or height.")
    add_p(doc, "The code scales the numbers, then fits logistic regression. It picks the winner on validation macro-F1. The winner is G_gridsearch_gps_3fold. The test pile was scored one time.")
    add_table(doc, ["Score", "Validation", "Test"], [
        ["Macro-F1", "0.406", "0.373"],
        ["Accuracy", "0.805", "0.787"],
    ])
    add_table(doc, ["Class", "Test F1", "Test photos"], [
        ["Littering / garbage", "1.000", "132"],
        ["Vandalism", "0.793", "182"],
        ["Broken road sign", "0.739", "68"],
        ["Pothole", "0.077", "48"],
        ["Damaged road", "0.000", "10"],
        ["Illegal parking", "0.000", "4"],
        ["Mixed issues", "0.000", "3"],
    ])
    add_p(doc, "A rule model on the same test photos scored 0.224. Your logistic regression scored 0.373. The Random Forest scored 0.510. Your ConvNeXt model scored 0.762. So this logistic model is a simple baseline. It shows that seven measurements are not enough for the rare classes.")
    add_p(doc, "Say this about litter. Every litter file name has GPS, and the other classes do not. gps_missing makes litter easy. Report that limit in your own words.")
    add_p(doc, "Scores are in 03_results/fonseka_logreg.")

    add_h(doc, "11. Job C — ConvNeXt V2")
    add_p(doc, "Open 02_notebooks/01_fonseka_convnextv2.ipynb. The model name on Hugging Face is facebook/convnextv2-base-22k-224. The whole network was trained. The backbone was not frozen.")
    add_p(doc, "Training used the 2,893 train photos. The saved round is the one with the best validation macro-F1. That was epoch 3. Epoch 4 was lower, so epoch 3 was kept. The 447 test photos were scored one time after that choice.")
    add_table(doc, ["Round", "Train macro-F1", "Validation macro-F1"], [
        ["Epoch 1", "0.603", "0.798"],
        ["Epoch 2", "0.878", "0.811"],
        ["Epoch 3 (saved)", "0.953", "0.835"],
        ["Epoch 4", "0.985", "0.814"],
    ])
    add_table(doc, ["Test macro-F1", "Test accuracy", "Test photos"], [
        ["0.762", "0.969", "447"],
    ])
    add_p(doc, "Validation macro-F1 is 0.835 and test macro-F1 is 0.762. Say both numbers. The test number is the honest final score. Accuracy 0.969 looks stronger because common classes are easier. Lead with macro-F1.")
    add_p(doc, "On the test pile, ViT scored 0.858, fine-tuned SigLIP scored 0.825, DINOv2 scored 0.783, and your ConvNeXt scored 0.762. Your model is one of the four photo models. It is also the model later used for the safety-set experiment.")
    add_p(doc, "The notebook was written for Google Colab. The run is finished. Do not press Run all. Do not turn the test switch on again. Read the cells so you can explain the steps: load the frozen split, load ConvNeXt, train, keep the best validation round, score the test once.")
    add_p(doc, "Scores are in 03_results/clf_fonseka. test_metrics.json is the final file.")

    add_h(doc, "12. Job D — DeepLabV3+")
    add_p(doc, "Open 02_notebooks/07_fonseka_deeplabv3.ipynb. The model is DeepLabV3+ with a ResNet-50 encoder. The task is binary: damage versus background. It is not a seven-class mask.")
    add_p(doc, "Only photos with a checked mask are used: 324 train, 64 validation, 48 test. SAM 2 suggested regions. A person checked them. You explain the trained DeepLab model.")
    add_p(doc, "The saved round is epoch 6, because validation damage IoU was highest there: 0.606.")
    add_table(doc, ["Score", "Number"], [
        ["Best validation damage IoU", "0.606"],
        ["Test mIoU", "0.691"],
        ["Test damage IoU", "0.581"],
        ["Test masks", "48"],
    ])
    add_p(doc, "SegFormer-B2 had a higher validation damage IoU, 0.621. On the 48 test masks, your DeepLab damage IoU is 0.581 and SegFormer is 0.575. With only 48 test masks, say both facts and do not claim a large win. YOLOv8-seg test damage IoU is 0.485.")
    add_p(doc, "Scores are in 03_results/deeplabv3_fonseka.")

    add_h(doc, "13. The labelling task that is still open")
    add_p(doc, "You and Weerasinghe are labelling urgency by looking at photos. Type 1, 2, 3, or 4 from the photo. 1 is small. 2 is a normal queue. 3 is priority. 4 is urgent danger.")
    add_p(doc, "Do not copy the formula urgency into the label column. The same 64 validation photos are labelled by both of you. Each of you also has 75 different training photos. Do not label the test photos yet. When the CSV is finished, send that file back. The comparison page stays empty until both files arrive.")
    add_p(doc, "The labelling notebook is 02_notebooks/15_urgency_label_colab.ipynb. It needs no GPU. Upload your image zip, press 1 to 4, then use the download link in that same cell.")

    zip_map(doc, [
        ["01_code", "gps.py, audit.py, and the logistic regression scripts"],
        ["02_notebooks", "ConvNeXt notebook, DeepLab notebook, urgency-label notebook"],
        ["03_results/fonseka_logreg", "Logistic regression scores"],
        ["03_results/clf_fonseka", "ConvNeXt V2 scores"],
        ["03_results/deeplabv3_fonseka", "DeepLabV3+ scores"],
    ])
    qa(doc, [
        ("What did you do?", "I read GPS from file names without filling missing pins. I explain logistic regression, ConvNeXt V2, and DeepLabV3+."),
        ("What is your class score?", "ConvNeXt V2 test macro-F1 is 0.762 on 447 photos. Validation macro-F1 was 0.835 at epoch 3."),
        ("What is your mask score?", "DeepLabV3+ test damage IoU is 0.581 on 48 checked masks. Validation damage IoU was 0.606."),
        ("Why is litter perfect in logistic regression?", "Every litter file name has GPS. The other classes do not. The model sees that the GPS flag is missing or present."),
        ("Did you train SegMAN?", "No. My mask model is DeepLabV3+."),
    ])
    save_doc(doc, path)


def doc_weerasinghe(path: Path):
    doc = new_doc()
    cover(doc, "Weerasinghe R. A.", "IT25102547", "Grouping, cleaning, DINOv2, YOLOv8-seg, and duplicate pairs")
    shared_project(doc)
    group_table(doc)
    rules(doc)
    add_h(doc, "8. Your four jobs")
    add_bullets(doc, [
        "Job A. Group copy photos so they cannot leak into two piles.",
        "Job B. Remove junk photos and keep the official set.",
        "Job C. Explain DINOv2, your class model.",
        "Job D. Explain YOLOv8-seg and the duplicate-pair search.",
    ])
    add_p(doc, "A file named weerasinghe_forest stores the Random Forest. Samarakoon explains that model. Your class model is DINOv2.")

    add_h(doc, "9. Job A — grouping")
    add_p(doc, "Open 01_code/grouping.py. The function assign_groups builds a group id.")
    add_p(doc, "Exact copies share a hash. Near copies are linked when the difference fingerprint is close. A union-find structure joins those links into one group. Every photo in one group goes to the same split pile. That is how a copy is kept out of both train and test.")
    add_p(doc, "On the official 4,452 photos, the group count matches the photo count for scoring. 23 rows sit in a cross-class group and were handled in the audit. The frozen split has leakage 0 on the rule the group set: same group id does not cross piles.")

    add_h(doc, "10. Job B — cleaning")
    add_p(doc, "Open 01_code/preprocess.py. This script drops unusable photos, keeps one official image per kept row, and writes the letterbox image for later training.")
    add_p(doc, "What happened. 9,660 photos were scanned. 4,452 stayed in the official score set. 5,208 were dropped. Extra augmented copies can exist for training experiments. The reported scores use eval_primary only. Do not mix the extra copies into validation or test.")

    add_h(doc, "11. Job C — DINOv2")
    add_p(doc, "Open 02_notebooks/02_weerasinghe_dinov2.ipynb. The model name is facebook/dinov2-base. The backbone stays frozen. Only the small head on top is trained. That is different from ConvNeXt, SigLIP, and ViT, where the backbone was trained too.")
    add_p(doc, "The saved round is epoch 2. Validation macro-F1 was 0.794. Epoch 3 was a little lower, so epoch 2 was kept. The test was scored one time.")
    add_table(doc, ["Round", "Train macro-F1", "Validation macro-F1"], [
        ["Epoch 1", "0.633", "0.688"],
        ["Epoch 2 (saved)", "0.803", "0.794"],
        ["Epoch 3", "0.844", "0.790"],
    ])
    add_table(doc, ["Test macro-F1", "Test accuracy", "Test photos"], [
        ["0.783", "0.949", "447"],
    ])
    add_p(doc, "Your test macro-F1 is 0.783. ViT is 0.858. Fine-tuned SigLIP is 0.825. ConvNeXt is 0.762. The Random Forest is 0.510. You can say a frozen backbone still beat the simple baselines, and a trained backbone can go higher.")
    add_p(doc, "The same DINOv2 features are reused later for duplicate search. You can say one embedding serves the class head and the duplicate check.")
    add_p(doc, "Scores are in 03_results/clf_weerasinghe. The notebook is finished. Do not run the test again.")

    add_h(doc, "12. Job D — YOLOv8-seg")
    add_p(doc, "Open 02_notebooks/08_weerasinghe_yolov8seg.ipynb. The model is YOLOv8n-seg. The n means the small size. The task is damage versus background on checked masks: 324 train, 64 validation, 48 test.")
    add_table(doc, ["Score", "Number"], [
        ["Best validation damage IoU", "0.567"],
        ["Test mIoU", "0.558"],
        ["Test damage IoU", "0.485"],
        ["Test masks", "48"],
    ])
    add_p(doc, "DeepLab test damage IoU is 0.581. SegFormer-B2 test damage IoU is 0.575. Your YOLO score is lower on this small mask set. Say the model size and the mask count. Do not claim YOLO won this comparison.")
    add_p(doc, "Scores are in 03_results/yolov8seg_weerasinghe.")

    add_h(doc, "13. Duplicate pairs")
    add_p(doc, "Open 02_notebooks/13_weerasinghe_duplicate_merge.ipynb. This search uses DINOv2 embeddings plus GPS.")
    add_p(doc, "A pair is kept when three things are true. The class name matches. The group id is different. The photos are within 50 metres, or the cosine similarity is at least 0.92 and the photos are within 80 metres.")
    add_table(doc, ["Result", "Number"], [
        ["Photos with GPS", "1,318"],
        ["Candidate pairs", "252"],
        ["Time column", "Not in the split file"],
    ])
    add_p(doc, "All 1,318 GPS photos are litter. The coordinates come from the file name. Many of those coordinates are outside Sri Lanka. There is no capture time, so two close photos can still be two different days. These 252 rows are candidates. A person has not confirmed each pair as the same incident.")
    add_p(doc, "Files are in 03_results/duplicate_merge_weerasinghe. summary.json holds the counts. duplicate_candidates.csv holds the pairs.")

    add_h(doc, "14. The labelling task that is still open")
    add_p(doc, "You and Fonseka are labelling urgency by looking at photos. Type 1, 2, 3, or 4 from the photo. 1 is small. 2 is a normal queue. 3 is priority. 4 is urgent danger.")
    add_p(doc, "Do not copy the formula urgency into the label column. Both of you label the same 64 validation photos. Each of you also has 75 different training photos. Do not label the test photos yet. Send the finished CSV back. The comparison stays out of the report until both files arrive.")
    add_p(doc, "The notebook is 02_notebooks/15_urgency_label_colab.ipynb. It needs no GPU. Upload your own image zip. Press 1 to 4. Use the download link in that same cell.")

    zip_map(doc, [
        ["01_code", "grouping.py and preprocess.py"],
        ["02_notebooks", "DINOv2, YOLOv8-seg, duplicate search, urgency labels"],
        ["03_results/clf_weerasinghe", "DINOv2 scores"],
        ["03_results/yolov8seg_weerasinghe", "YOLOv8-seg scores"],
        ["03_results/duplicate_merge_weerasinghe", "252 candidate pairs"],
    ])
    qa(doc, [
        ("What did you do?", "I grouped copies, cleaned the photo set, and I explain DINOv2, YOLOv8-seg, and the duplicate search."),
        ("What is your class score?", "DINOv2 test macro-F1 is 0.783 on 447 photos. The backbone was frozen. The saved round is epoch 2, with validation macro-F1 0.794."),
        ("What is your mask score?", "YOLOv8n-seg test damage IoU is 0.485 on 48 masks. Validation damage IoU was 0.567."),
        ("How many duplicate pairs?", "252 candidate pairs from 1,318 GPS photos. There is no time column, so these pairs are candidates."),
        ("Is the Random Forest yours?", "Samarakoon explains the Random Forest. My class model is DINOv2."),
    ])
    save_doc(doc, path)


def doc_wimalasiri(path: Path):
    doc = new_doc()
    cover(doc, "Wimalasiri K. T. M.", "IT25102543", "Square resize, SigLIP, SegFormer-B2, and safety sets")
    shared_project(doc)
    group_table(doc)
    rules(doc)
    add_h(doc, "8. Your four jobs")
    add_bullets(doc, [
        "Job A. Resize each photo to a square without stretching it.",
        "Job B. Explain SigLIP, first with no training, then after fine-tuning.",
        "Job C. Explain SegFormer-B2, your damage-mask model.",
        "Job D. Explain the conformal safety sets.",
    ])

    add_h(doc, "9. Job A — square resize")
    add_p(doc, "Open 01_code/letterbox.py. The function letterbox_image fits a photo inside a square and pads the empty sides with grey, RGB 114, 114, 114.")
    add_p(doc, "The photo keeps its shape. A wide crack stays a wide crack. Stretching a wide photo into a square can make a crack look like a pothole. The official size for the class photos is 384 by 384. Say that you owned this step.")

    add_h(doc, "10. Job B — SigLIP")
    add_p(doc, "Open 02_notebooks/03_wimalasiri_siglip.ipynb. The model name is google/siglip-base-patch16-224.")
    add_p(doc, "There are two scores. Learn both.")
    add_p(doc, "Zero-shot means the model saw text prompts and the validation photos, with no task training. Validation macro-F1 was 0.386. That run has no test score. Say the prompts alone were not enough.")
    add_p(doc, "Fine-tuning trained the network on the 2,893 train photos. The backbone was not frozen. The saved round is epoch 4. Epoch 1 was almost as high. Epoch 2 dropped. Epoch 4 was kept because validation macro-F1 was the best, 0.769.")
    add_table(doc, ["Round", "Train macro-F1", "Validation macro-F1"], [
        ["Epoch 1", "0.614", "0.769"],
        ["Epoch 2", "0.817", "0.700"],
        ["Epoch 3", "0.829", "0.759"],
        ["Epoch 4 (saved)", "0.900", "0.769"],
    ])
    add_table(doc, ["Test macro-F1", "Test accuracy", "Test photos"], [
        ["0.825", "0.955", "447"],
    ])
    add_p(doc, "Your fine-tuned test macro-F1 is 0.825. ViT is 0.858. DINOv2 is 0.783. ConvNeXt is 0.762. Quote 0.825 as the fine-tuned test score. Quote 0.386 as the zero-shot validation score. Do not call the 0.825 score a zero-shot score.")
    add_p(doc, "Scores are in 03_results/clf_wimalasiri. zeroshot_val.json is the 0.386 file. test_metrics.json is the 0.825 file.")

    add_h(doc, "11. Job C — SegFormer-B2")
    add_p(doc, "Open 02_notebooks/09_wimalasiri_segformer_b2.ipynb. The model name is nvidia/mit-b2. The task is damage versus background. Mask counts are 324 train, 64 validation, and 48 test.")
    add_p(doc, "The project plan names SegMAN as the main mask architecture. A ready SegMAN checkpoint was not used. SegMAN was not trained. You trained SegFormer-B2. Say that sentence clearly.")
    add_p(doc, "The saved round is epoch 5. Validation damage IoU was 0.621. Later epochs were lower, so epoch 5 was kept.")
    add_table(doc, ["Score", "Number"], [
        ["Best validation damage IoU", "0.621"],
        ["Test mIoU", "0.667"],
        ["Test damage IoU", "0.575"],
        ["Test masks", "48"],
    ])
    add_p(doc, "Your validation damage IoU is the highest of the three trained mask models. DeepLab validation damage IoU is 0.606. YOLOv8-seg is 0.567. On the 48 test masks, DeepLab damage IoU is 0.581 and yours is 0.575. Say the validation win, and say the test order as well. Forty-eight masks is a small test.")
    add_p(doc, "Scores are in 03_results/segformer_b2_wimalasiri.")

    add_h(doc, "12. Job D — safety sets")
    add_p(doc, "Open 02_notebooks/12_wimalasiri_conformal.ipynb. This step uses the saved ConvNeXt V2 model. You did not retrain it. You only set a threshold.")
    add_p(doc, "The 445 calibration photos set the threshold. The target coverage is 90 percent, so alpha is 0.1. The threshold qhat is 0.121. A class enters the prediction set when its probability clears that threshold. The plan was: if the set has more than one class, a person reviews the photo.")
    add_table(doc, ["Result", "Number"], [
        ["Calibration photos", "445"],
        ["Test photos", "447"],
        ["Target coverage", "0.900"],
        ["Real test coverage", "0.975"],
        ["Average set size", "1.0"],
        ["Share sent to a person by set size", "0.0"],
    ])
    add_p(doc, "Coverage is above the target. That part worked. Every test set still has one class, because ConvNeXt was very sure. The set-size rule sent no photo to a person. Say that as a result. It is a real finding. Illegal parking and urgency 4 can still be flagged by other rules. Those flags are separate from this set-size result.")
    add_p(doc, "Files are in 03_results/conformal_wimalasiri. summary.json holds the numbers. test_prediction_sets.csv holds one row per test photo.")

    zip_map(doc, [
        ["01_code", "letterbox.py and the resize helpers"],
        ["02_notebooks", "SigLIP, SegFormer-B2, conformal safety"],
        ["03_results/clf_wimalasiri", "Zero-shot and fine-tuned SigLIP scores"],
        ["03_results/segformer_b2_wimalasiri", "SegFormer-B2 scores"],
        ["03_results/conformal_wimalasiri", "Safety-set scores"],
    ])
    qa(doc, [
        ("What did you do?", "I resize photos without stretching them. I explain SigLIP, SegFormer-B2, and the conformal safety sets."),
        ("What is your class score?", "Fine-tuned SigLIP test macro-F1 is 0.825. Zero-shot validation macro-F1 is 0.386."),
        ("What is your mask score?", "SegFormer-B2 validation damage IoU is 0.621. Test damage IoU is 0.575 on 48 masks."),
        ("Did you train SegMAN?", "No. SegMAN is the planned name. The trained model is SegFormer-B2."),
        ("Did the safety rule send photos to a person?", "No. Coverage was 0.975 and every set had one class, so the review rate was 0."),
    ])
    save_doc(doc, path)


def doc_herath(path: Path):
    doc = new_doc()
    cover(doc, "Herath H. M. S. S.", "IT25102548", "Class names, ViT, and Depth Anything V2")
    shared_project(doc)
    group_table(doc)
    rules(doc)
    add_h(doc, "8. Your three jobs")
    add_bullets(doc, [
        "Job A. Map each folder to one of the seven class names.",
        "Job B. Explain ViT, your class model. This model has the highest test macro-F1.",
        "Job C. Explain Depth Anything V2.",
    ])

    add_h(doc, "9. Job A — class names")
    add_p(doc, "Open 01_code/taxonomy.py. class_rows reads the seven classes from the project config. folder_to_slug turns a folder path into a class slug. slug_to_folder does the reverse. unique_stem strips the Roboflow suffix so copies of one original photo can be recognised.")
    add_p(doc, "The seven folders are the seven names in section 1. You can say you owned the class map. A wrong folder name would have trained the models on the wrong label.")

    add_h(doc, "10. Job B — ViT")
    add_p(doc, "Open 02_notebooks/04_herath_vit.ipynb. The model name is google/vit-base-patch16-224. ViT means Vision Transformer. The photo is cut into small patches. The backbone was trained. It was not frozen.")
    add_p(doc, "The saved round is epoch 2. Validation macro-F1 was 0.782. Later rounds were lower on validation, so epoch 2 was kept. The test was scored one time.")
    add_table(doc, ["Round", "Train macro-F1", "Validation macro-F1"], [
        ["Epoch 1", "0.602", "0.743"],
        ["Epoch 2 (saved)", "0.845", "0.782"],
        ["Epoch 3", "0.939", "0.752"],
        ["Epoch 4", "0.986", "0.778"],
    ])
    add_table(doc, ["Test macro-F1", "Test accuracy", "Test photos"], [
        ["0.858", "0.971", "447"],
    ])
    add_p(doc, "Your test macro-F1, 0.858, is the highest class score in the group. Fine-tuned SigLIP is 0.825. DINOv2 is 0.783. ConvNeXt is 0.762. The Random Forest is 0.510. Lead with 0.858 macro-F1. Accuracy 0.971 is secondary.")
    add_p(doc, "Validation was 0.782 and test was 0.858. The test score is higher than the validation score. Say both. The test pile was still scored only once, after the saved round was chosen.")
    add_p(doc, "Scores are in 03_results/clf_herath. The notebook is finished. Do not run the test again.")

    add_h(doc, "11. Job C — Depth Anything V2")
    add_p(doc, "Open 02_notebooks/10_herath_depth_anything_v2.ipynb. The model name is depth-anything/Depth-Anything-V2-Small-hf. It ran on the 484 photos that have a checked mask.")
    add_p(doc, "The model returns a depth pattern for that one photo. The pattern is scaled between 0 and 1 inside the photo. Three numbers are saved.")
    add_bullets(doc, [
        "damage_area_ratio — share of the photo covered by the mask. Mean 0.357.",
        "obstruction_ratio — share of the lower half covered by the mask. Mean 0.332.",
        "rel_depth_contrast — difference between depth inside the mask and depth outside the mask. Mean 0.272.",
    ])
    add_p(doc, "Say this sentence: these numbers are relative cues. A centimetre depth is not claimed. There is no test-once switch on this notebook, because it does not pick a class. The urgency formula, owned by Samarakoon, uses your three numbers. The web dashboard is also owned by Samarakoon.")
    add_p(doc, "Files are in 03_results/depth_anything_v2_herath. summary.json holds the means. geometry_features.csv holds one row per masked photo.")

    zip_map(doc, [
        ["01_code", "taxonomy.py and encoding.py"],
        ["02_notebooks", "ViT and Depth Anything V2"],
        ["03_results/clf_herath", "ViT scores"],
        ["03_results/depth_anything_v2_herath", "Relative depth numbers"],
    ])
    qa(doc, [
        ("What did you do?", "I mapped the seven class folders, and I explain ViT and Depth Anything V2."),
        ("What is your class score?", "ViT test macro-F1 is 0.858 on 447 photos. That is the highest class score. The saved round is epoch 2, with validation macro-F1 0.782."),
        ("Is the depth in centimetres?", "No. It is a relative pattern inside one photo. Mean damage area is 0.357 of the image."),
        ("Who owns the dashboard?", "Samarakoon owns the web dashboard. My depth numbers feed the urgency formula on that page."),
        ("Does the page send a fine?", "No. The dashboard shows a class, a formula urgency, and a review flag."),
    ])
    save_doc(doc, path)


MEMBERS = [
    {
        "key": "Samarakoon_IT25102545",
        "doc": doc_samarakoon,
        "code": [
            ROOT / "members/05_IT25102545_feature_engineering/code/hashes.py",
            ROOT / "members/05_IT25102545_feature_engineering/code/quality.py",
            ROOT / "src/urbanrepair360/models/weerasinghe_forest.py",
            ROOT / "scripts/run_weerasinghe_forest.py",
        ],
        "notebooks": [
            NB / "11_fusion_impact_index.ipynb",
            NB / "14_samarakoon_dashboard.ipynb",
        ],
        "results": [
            ROOT / "artifacts/metrics/weerasinghe_forest",
            ROOT / "artifacts/metrics/fusion_impact",
            ROOT / "artifacts/metrics/dashboard_samarakoon",
        ],
    },
    {
        "key": "Fonseka_IT25102546",
        "doc": doc_fonseka,
        "code": [
            ROOT / "members/01_IT25102546_missing_data/01_IT25102546_missing_data/code/gps.py",
            ROOT / "members/01_IT25102546_missing_data/01_IT25102546_missing_data/code/audit.py",
            ROOT / "members/01_IT25102546_missing_data/01_IT25102546_missing_data/code/missing_data.py",
            ROOT / "src/urbanrepair360/models/fonseka_logreg.py",
            ROOT / "scripts/run_fonseka_logreg.py",
        ],
        "notebooks": [
            NB / "01_fonseka_convnextv2.ipynb",
            NB / "07_fonseka_deeplabv3.ipynb",
            NB / "15_urgency_label_colab.ipynb",
        ],
        "results": [
            ROOT / "artifacts/metrics/fonseka_logreg",
            ROOT / "artifacts/metrics/clf_fonseka",
            ROOT / "artifacts/metrics/deeplabv3_fonseka",
        ],
    },
    {
        "key": "Weerasinghe_IT25102547",
        "doc": doc_weerasinghe,
        "code": [
            ROOT / "members/02_IT25102547_outlier_removal/02_IT25102547_outlier_removal/code/grouping.py",
            ROOT / "members/02_IT25102547_outlier_removal/02_IT25102547_outlier_removal/code/preprocess.py",
        ],
        "notebooks": [
            NB / "02_weerasinghe_dinov2.ipynb",
            NB / "08_weerasinghe_yolov8seg.ipynb",
            NB / "13_weerasinghe_duplicate_merge.ipynb",
            NB / "15_urgency_label_colab.ipynb",
        ],
        "results": [
            ROOT / "artifacts/metrics/clf_weerasinghe",
            ROOT / "artifacts/metrics/yolov8seg_weerasinghe",
            ROOT / "artifacts/metrics/duplicate_merge_weerasinghe",
        ],
    },
    {
        "key": "Wimalasiri_IT25102543",
        "doc": doc_wimalasiri,
        "code": [
            ROOT / "members/03_IT25102543_normalization/code/letterbox.py",
            ROOT / "members/03_IT25102543_normalization/code/normalization.py",
            ROOT / "members/03_IT25102543_normalization/code/transforms.py",
        ],
        "notebooks": [
            NB / "03_wimalasiri_siglip.ipynb",
            NB / "09_wimalasiri_segformer_b2.ipynb",
            NB / "12_wimalasiri_conformal.ipynb",
        ],
        "results": [
            ROOT / "artifacts/metrics/clf_wimalasiri",
            ROOT / "artifacts/metrics/segformer_b2_wimalasiri",
            ROOT / "artifacts/metrics/conformal_wimalasiri",
        ],
    },
    {
        "key": "Herath_IT25102548",
        "doc": doc_herath,
        "code": [
            ROOT / "members/04_IT25102548_encoding/code/taxonomy.py",
            ROOT / "members/04_IT25102548_encoding/code/encoding.py",
        ],
        "notebooks": [
            NB / "04_herath_vit.ipynb",
            NB / "10_herath_depth_anything_v2.ipynb",
        ],
        "results": [
            ROOT / "artifacts/metrics/clf_herath",
            ROOT / "artifacts/metrics/depth_anything_v2_herath",
        ],
    },
]


def copy_into(src: Path, dest_dir: Path):
    if not src.exists():
        raise FileNotFoundError(src)
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / src.name
    skip = {".pt", ".pth", ".ckpt", ".bin", ".safetensors"}
    if src.is_dir():
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(
            src,
            target,
            ignore=lambda _dir, names: [n for n in names if Path(n).suffix.lower() in skip],
        )
    else:
        if src.suffix.lower() in skip:
            return
        shutil.copy2(src, target)


def build_one(spec: dict):
    pack = OUT_DIR / spec["key"]
    if pack.exists():
        shutil.rmtree(pack)
    pack.mkdir(parents=True)
    doc_name = f"00_READ_ME_FIRST_{spec['key']}.docx"
    spec["doc"](pack / doc_name)
    for src in spec["code"]:
        copy_into(src, pack / "01_code")
    for src in spec["notebooks"]:
        copy_into(src, pack / "02_notebooks")
    for src in spec["results"]:
        copy_into(src, pack / "03_results")
    zip_path = OUT_DIR / f"{spec['key']}.zip"
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file in pack.rglob("*"):
            if file.is_file():
                zf.write(file, arcname=str(Path(spec["key"]) / file.relative_to(pack)))
    return zip_path


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    made = []
    for spec in MEMBERS:
        zip_path = build_one(spec)
        shutil.copy2(zip_path, DOWNLOADS / zip_path.name)
        made.append(zip_path)
        print(f"{zip_path.name}\t{zip_path.stat().st_size}")
    print("DOWNLOADS", DOWNLOADS)


if __name__ == "__main__":
    main()
