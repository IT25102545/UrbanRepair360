"""Build a simple UrbanRepair360 viva / system explanation Word document."""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt

ROOT = Path(r"d:\PROJECTS\AIML NEW")
OUT_DOWNLOADS = Path(r"c:\Users\User\Downloads\UrbanRepair360_Viva_System_Guide.docx")
OUT_REPORTS = ROOT / "reports" / "UrbanRepair360_Viva_System_Guide.docx"


def main():
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")

    def h(text, level=1):
        doc.add_heading(text, level=level)

    def p(text):
        para = doc.add_paragraph()
        run = para.add_run(text)
        run.font.size = Pt(11)
        return para

    def bullet(text):
        para = doc.add_paragraph(text, style="List Bullet")
        for run in para.runs:
            run.font.size = Pt(11)

    def center(text, size=12, bold=False):
        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run(text)
        run.bold = bold
        run.font.size = Pt(size)

    def qa(q, a):
        para = doc.add_paragraph()
        rq = para.add_run("Q: " + q)
        rq.bold = True
        rq.font.size = Pt(11)
        para2 = doc.add_paragraph()
        ra = para2.add_run("A: " + a)
        ra.font.size = Pt(11)

    center("Sri Lanka Institute of Information Technology", 14, True)
    center("IT2011 - Artificial Intelligence and Machine Learning", 12)
    center("Year 2, Semester 1 - 2026", 12)
    center("", 12)
    center("UrbanRepair360", 22, True)
    center("Simple System Explanation + Viva Q&A Guide", 14, True)
    center("Group 23", 13, True)

    h("Group members")
    bullet("Samarakoon M. S. A. D. - IT25102545 (Leader)")
    bullet("Fonseka D. V. A. N. - IT25102546")
    bullet("Weerasinghe R. A. - IT25102547")
    bullet("Wimalasiri W. A. S. D. - IT25102543")
    bullet("Herath H. M. S. N. - IT25102548")

    doc.add_page_break()

    h("1. What is UrbanRepair360?")
    p(
        "UrbanRepair360 is a research system that helps a city repair team understand street problems from photos."
    )
    p("A citizen or officer takes a photo. The system then tries to answer four practical questions:")
    bullet("What is the issue? (litter, pothole, vandalism, broken sign, damaged road, illegal parking, or mixed issues)")
    bullet("Where is the damage in the photo? (segmentation mask)")
    bullet("How urgent is it? (levels 1 to 4)")
    bullet("Should a human check it before action? (Needs a person)")
    p(
        "Important: this is a decision-support tool. It does not automatically issue parking fines or close cases without an officer."
    )

    h("2. Why did we build it this way?")
    p('A normal classifier only says "this is a pothole." That is not enough for municipal work.')
    p("Officers also need:")
    bullet("How large the damage looks")
    bullet("Whether the report may be a duplicate")
    bullet("Whether the model is unsure")
    bullet("A simple queue they can open on phone and laptop")
    p("So we designed a full pipeline, not only one deep-learning model.")

    h("3. System flow (easy view)")
    p("Step 1 - Data audit: remove blank, mosaic, and unusable images from the original 9,660 photos.")
    p("Step 2 - Grouped split: keep related images together so the same scene does not leak into train and test.")
    p("Step 3 - Classify the issue type with classical ML baselines and modern vision models.")
    p("Step 4 - Segment the damage area on a smaller human-checked mask set.")
    p("Step 5 - Estimate relative geometry with Depth Anything (not centimetre depth).")
    p("Step 6 - Compute a transparent urgency score from clear weights.")
    p("Step 7 - Add uncertainty checks (conformal prediction) and human-review rules.")
    p("Step 8 - Show results in a mobile app + officer dashboard with online sync.")

    h("4. Dataset and split (why this matters)")
    p("Source: Road Issues Detection Dataset (Kaggle).")
    p("After audit, modelling set = 4,452 images.")
    bullet("Train: 2,893")
    bullet("Validation: 667")
    bullet("Calibration: 445 (for conformal thresholds only)")
    bullet("Test: 447 (used once for final scores)")
    p("Why grouped split?")
    p(
        "If near-duplicate photos of the same place appear in both train and test, scores look better than real life. "
        "We split by group_id so one group never crosses sets. Seed was frozen (42) so results stay reproducible."
    )
    p("Why macro-F1 instead of accuracy?")
    p(
        "Classes are imbalanced. Accuracy can look high if the model mostly predicts common classes. "
        "Macro-F1 gives every class equal weight, which is fairer for rare classes like illegal parking and mixed issues."
    )

    h("5. Models we used and why")

    h("5.1 Classical baselines", 2)
    p("Logistic Regression (Fonseka)")
    bullet("Why: simple, explainable first baseline")
    bullet("Also tested a missing-GPS feature because GPS was available mainly for littering")
    bullet("Test macro-F1 about 0.373 (weak, as expected)")
    p("Random Forest")
    bullet("Why: strong classical model for tabular quality features")
    bullet("Test macro-F1 about 0.510")
    p("Why keep weak baselines?")
    p(
        "They prove that deep vision models are actually helping, and they give a fair comparison line for the viva."
    )

    h("5.2 Deep classifiers", 2)
    p("We compared several pretrained vision backbones on the same frozen split:")
    bullet("ViT-B/16 (Herath) - test macro-F1 0.858 (best)")
    bullet("SigLIP (Wimalasiri) - test macro-F1 0.825")
    bullet("DINOv2 (Weerasinghe) - test macro-F1 0.783")
    bullet("ConvNeXt V2 (Fonseka) - test macro-F1 0.762")
    p("Why these models?")
    bullet("ViT: strong modern transformer baseline for image classification")
    bullet("SigLIP: vision-language style encoder; useful when classes are described by text concepts")
    bullet("DINOv2: self-supervised features that often transfer well with limited labels")
    bullet("ConvNeXt V2: modern CNN that is still competitive and easy to fine-tune")
    p("Why not use only the best model?")
    p(
        "Comparing families shows whether gains come from the data pipeline or from one lucky architecture. "
        "For the dashboard demo we also use a light on-device heuristic detector, because Colab research weights "
        "are too heavy for a phone browser."
    )

    h("5.3 Segmentation models", 2)
    p("Segmentation answers: where is the damage?")
    p("Trained on a smaller human-checked mask subset (not the full 4,452).")
    bullet("DeepLabV3+ (Fonseka): test mIoU 0.691, damage IoU 0.581 (best damage IoU on test)")
    bullet("SegFormer-B2 (Wimalasiri): test mIoU 0.667, damage IoU 0.575")
    bullet("YOLOv8n-seg (Weerasinghe): test mIoU 0.558, damage IoU 0.485")
    p("Why these three?")
    bullet("DeepLabV3+: classic strong semantic segmentation model")
    bullet("SegFormer: transformer segmentation that often works well on scenes")
    bullet("YOLO-seg: fast instance-style segmentation useful for deployment thinking")

    h("5.4 Depth Anything V2 (Herath)", 2)
    p("Why use depth?")
    p("Urgency should consider how severe the geometry looks, not only the class name.")
    p("Why only relative depth?")
    p(
        "A single phone photo cannot safely give centimetre pothole depth without camera calibration. "
        "So we use relative contrast only, and we say that clearly."
    )

    h("5.5 Urgency formula", 2)
    p("Urgency is transparent, not a black box:")
    bullet("Hazard by class: 40%")
    bullet("Damage area: 25%")
    bullet("Obstruction (lower half of image): 20%")
    bullet("Relative depth contrast: 15%")
    p("Then we map the score into urgency levels 1-4.")
    p("Why a formula instead of only a neural network?")
    p(
        "Officers can understand it. We also tested human urgency labels and a learned head; "
        "they did not clearly beat a simple class-hazard approach, so the dashboard keeps the formula."
    )

    h("5.6 Conformal prediction (Wimalasiri)", 2)
    p(
        "What it is: a statistical safety layer that can output a set of possible classes, not only one guess."
    )
    p("Target: about 90% coverage.")
    p("Result: about 97.5% empirical coverage on test, but sets were almost always size 1.")
    p("Why still useful to report?")
    p(
        "It is an honest research finding. Calibration alone did not create a useful unsure queue. "
        "So human-review rules (for example illegal parking and urgency 4) remain important."
    )

    h("5.7 Duplicate detection (Weerasinghe)", 2)
    p("Same incident can be reported twice.")
    p(
        "Our rule looks for same class + nearby GPS (about 50 m) or very similar visual embedding within about 80 m."
    )
    p("Why precision matters: wrongly merging two different cases is worse than leaving both open.")

    h("6. Mobile app and dashboard (online system)")
    p("We built a Cloudflare Pages pack so the project can be shown online:")
    bullet("Mobile page: capture / gallery / short video -> detect -> send")
    bullet("Dashboard: officer queue, map, status updates, delete case")
    bullet("API /api/jobs: shared inbox so phone and laptop sync")
    p("Status meanings:")
    bullet("Queued: normal waiting list")
    bullet("Needs a person: human must review before hard action")
    bullet("Repairing: work started")
    bullet("Done: finished")
    p('Why "Needs a person"?')
    p(
        "Especially for illegal parking and high-urgency or uncertain cases. "
        "Research ethics lock: no automatic fines."
    )

    h("7. Ethics and honesty")
    bullet("No automatic parking penalties")
    bullet("Option to redact personal identifiers (research blur)")
    bullet("No fake GPS imputation for classes that never had GPS")
    bullet("No centimetre-depth claim from monocular depth")
    bullet("Test set used once; primary metrics locked before model shopping")
    p(
        "We also record what was not finished (for example full repair verification pairs), so the report stays honest."
    )

    h("8. Who did what (for viva)")
    bullet("Samarakoon (Leader): audit features, Random Forest line, urgency fusion, dashboard/system leadership")
    bullet("Fonseka: GPS/logreg baseline, ConvNeXt V2, DeepLabV3+, urgency labels")
    bullet("Weerasinghe: grouping/duplicates, DINOv2, YOLO-seg, urgency labels")
    bullet("Wimalasiri: letterbox prep, SigLIP, SegFormer, conformal prediction")
    bullet("Herath: taxonomy, ViT-B/16 (best classifier), Depth Anything")

    h("Suggested presenting order", 2)
    bullet("1. Samarakoon - open, problem, audit, urgency, dashboard")
    bullet("2. Weerasinghe - grouping, duplicates, DINOv2, YOLO-seg")
    bullet("3. Fonseka - GPS, LogReg, ConvNeXt, DeepLab")
    bullet("4. Wimalasiri - SigLIP, SegFormer, conformal")
    bullet("5. Herath - taxonomy, ViT, Depth Anything")
    bullet("6. Samarakoon - demo, limits, ethics, close")

    doc.add_page_break()
    h("9. Key numbers to remember")
    bullet("Modelling images: 4,452 (2893 / 667 / 445 / 447)")
    bullet("Best classifier: ViT-B/16 test macro-F1 = 0.858")
    bullet("SigLIP = 0.825 · DINOv2 = 0.783 · ConvNeXt V2 = 0.762")
    bullet("RF about 0.510 · LogReg about 0.373")
    bullet("Best segmentation damage IoU (test): DeepLabV3+ = 0.581 (mIoU 0.691)")
    bullet("Urgency weights: 0.40 / 0.25 / 0.20 / 0.15")
    bullet("Conformal: about 97.5% coverage, but singleton sets")
    bullet("Live demo URL: https://urbanrepair360.pages.dev/")

    doc.add_page_break()
    h("10. Viva Q&A (lecturer-style)")
    p("Use short answers. Speak the idea first, then one number if needed.")

    h("A. Problem and scope", 2)
    qa(
        "What problem are you solving?",
        "Municipal teams get many street photos, but a class label alone is not enough. "
        "We add localization, urgency, uncertainty, duplicate checks and a human review queue.",
    )
    qa(
        "Is this a production Sri Lankan city system?",
        "No. It is a research prototype on a public Kaggle road-issues dataset, plus a web demo. "
        "We do not claim Sri Lankan street performance without an external local test set.",
    )
    qa(
        "Why seven classes?",
        "They match the audited dataset taxonomy: litter, vandalism, broken road sign, damaged road, "
        "illegal parking, mixed issues, and pothole.",
    )

    h("B. Data and evaluation", 2)
    qa(
        "Why macro-F1?",
        "Because classes are imbalanced. Accuracy can hide weak rare-class performance. "
        "Macro-F1 averages F1 across classes equally.",
    )
    qa(
        "What is group leakage and how did you stop it?",
        "Leakage happens when near-duplicate or same-scene images appear in both train and test. "
        "We split by group_id so one group never crosses splits.",
    )
    qa(
        "Why freeze seed 42?",
        "So every member trains and compares on the same split. Otherwise score differences could come from reshuffling, not from the model.",
    )
    qa(
        "Why a calibration split?",
        "For conformal thresholds only. We do not update model weights on calibration data.",
    )
    qa(
        "Did you tune on the test set?",
        "No. Validation is for selection. Test is for one final report.",
    )

    h("C. Models and why this model", 2)
    qa(
        "Why start with Logistic Regression and Random Forest?",
        "They are transparent baselines. If deep models cannot beat them clearly, the deep pipeline is not justified.",
    )
    qa(
        "Why is ViT your best classifier?",
        "On the frozen test set, ViT-B/16 reached the highest macro-F1 (0.858). "
        "Transformers capture global image context well for scene-level municipal classes.",
    )
    qa(
        "Why try SigLIP too?",
        "SigLIP is a strong vision encoder trained with language alignment. "
        "It is a fair modern alternative to pure CNN/ViT classifiers and scored 0.825 macro-F1.",
    )
    qa(
        "Why DINOv2 if it is not the top score?",
        "DINOv2 gives robust self-supervised features. We include it to compare transfer learning styles, not only leaderboard chasing.",
    )
    qa(
        "Why ConvNeXt V2?",
        "It is a modern CNN family. CNNs are still strong for fine-tuning and were useful for conformal experiments.",
    )
    qa(
        "Why DeepLab, SegFormer and YOLO-seg together?",
        "They represent three common segmentation approaches: classic encoder-decoder, transformer segmentation, "
        "and fast YOLO-style segmentation. Comparing them is more informative than picking one without evidence.",
    )
    qa(
        "Which segmentation model is best?",
        "On the masked test subset, DeepLabV3+ had the highest damage IoU (0.581) and mIoU (0.691). "
        "SegFormer was close and stronger on some validation checks.",
    )
    qa(
        "Why not claim centimetre pothole depth?",
        "Monocular depth from one photo is relative. Without calibrated cameras, centimetre claims would be scientifically wrong.",
    )

    h("D. Urgency, uncertainty, ethics", 2)
    qa(
        "How do you compute urgency?",
        "A weighted formula: class hazard 0.40, area 0.25, obstruction 0.20, relative depth contrast 0.15, then bin into levels 1-4.",
    )
    qa(
        "Why not only use a neural urgency network?",
        "We collected human labels and tested a learned head. It did not clearly outperform a simple class-hazard approach, "
        "so we kept the transparent formula for the dashboard.",
    )
    qa(
        'What does "Needs a person" mean?',
        "A human officer must review before hard action. Used for illegal parking policy, high urgency, or uncertain cases. No automatic fines.",
    )
    qa(
        "What is conformal prediction in one sentence?",
        "A method that can return a set of plausible classes with a target coverage guarantee, instead of one overconfident label.",
    )
    qa(
        "Did conformal create a useful review queue?",
        "Coverage was high (about 97.5%), but sets were mostly size 1, so set-size-based abstention did not trigger. "
        "That is a reported limitation, not a hidden failure.",
    )
    qa(
        "How do you handle privacy?",
        "The mobile flow includes an optional redaction checkbox for personal identifiers before sending.",
    )

    h("E. System / demo questions", 2)
    qa(
        "How do phone and laptop sync?",
        "Both use the same Cloudflare site. Mobile POSTs to /api/jobs. Dashboard polls that API and shows the live inbox.",
    )
    qa(
        "What happens if API is missing?",
        "The static pages still open, but sync falls back to same-browser storage. That is why we deployed Pages Functions + KV.",
    )
    qa(
        "Can officers delete cases?",
        "Yes. Dashboard delete removes a live case from the shared inbox after confirmation.",
    )
    qa(
        "Is the on-device mobile detector the Colab model?",
        "No. The browser uses a lightweight research heuristic for demo responsiveness. Heavy Colab weights stay in the research pipeline.",
    )

    h("F. Hard questions (short honest answers)", 2)
    qa(
        "What is your biggest limitation?",
        "The main benchmark is an internal public dataset. We do not yet prove performance on an independent Sri Lankan street collection. "
        "Mask supervision is also much smaller than the classification set.",
    )
    qa(
        "What would you improve next?",
        "Local Sri Lankan external test set, stronger repair before/after verification, better uncertainty that creates real review sets, "
        "and deploying the best research weights in a server-side API.",
    )
    qa(
        "Did AI tools help you write code?",
        "Yes, as assistants for coding and documentation. Model choices, split rules, metrics and final claims were decided by the group "
        "against the locked research protocol.",
    )
    qa(
        "Why should we trust your comparison?",
        "Same audited data, same grouped split, same primary metrics locked before test, and baselines included. "
        "We report negative findings too, such as conformal singleton sets.",
    )

    doc.add_page_break()
    h("11. One-minute closing speech (optional)")
    p(
        "UrbanRepair360 is not only an image classifier. It is a leakage-controlled municipal vision pipeline that classifies issues, "
        "localizes damage, estimates transparent urgency, checks uncertainty and duplicates, and presents cases in an online "
        "mobile-dashboard workflow with human review. Our best classifier is ViT with 0.858 macro-F1, our best tested damage "
        "localization is DeepLabV3+, and our ethics rule is clear: no automatic fines. Needs a person when a human must decide."
    )

    OUT_REPORTS.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_DOWNLOADS)
    doc.save(OUT_REPORTS)
    print("saved", OUT_DOWNLOADS)
    print("saved", OUT_REPORTS)
    print("size_kb", round(OUT_DOWNLOADS.stat().st_size / 1024, 1))


if __name__ == "__main__":
    main()
