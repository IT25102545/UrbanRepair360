"""Fix critical issues in the lecturer research Word document."""
from pathlib import Path

from docx import Document

SRC = Path(r"c:\Users\User\Downloads\UrbanRepair360_Research.docx")
BACKUP = Path(r"c:\Users\User\Downloads\UrbanRepair360_Research_BEFORE_CHECK.docx")
OUT = SRC


def replace_para(para, new_text):
    if not para.runs:
        para.text = new_text
        return
    para.runs[0].text = new_text
    for run in para.runs[1:]:
        run.text = ""


def main():
    import shutil

    if not BACKUP.exists():
        shutil.copy2(SRC, BACKUP)
    doc = Document(str(SRC))

    # Executive summary closing
    for p in doc.paragraphs:
        if p.text.startswith("Overall, the project demonstrates"):
            replace_para(
                p,
                "Overall, the project demonstrates a carefully controlled internal benchmark and a research-oriented municipal workflow. "
                "Human urgency labels were collected for a validation comparison, but the learned urgency head did not clearly outperform a class-only hazard model. "
                "The report does not claim a trained SegMAN result, Sri Lankan external-set performance, or repair-verification performance, because those experiments were not completed.",
            )

        if p.text.startswith("The project uses the public Road Issues Detection Dataset and therefore evaluates internal performance"):
            replace_para(
                p,
                "The project uses the public Road Issues Detection Dataset and therefore evaluates internal performance rather than claiming that the reported scores represent performance on independently collected Sri Lankan streets. "
                "The dataset also contains filename GPS only for the littering class, so coordinates were not invented for other classes. "
                "Human urgency labels were collected for 150 training images and 64 shared validation images and are reported in Section 5.6. "
                "Before-and-after repair pairs were not available; repair verification remains future work.",
            )

        # Duplicate SAM paragraph wrongly placed under 3.1
        if (
            p.text.startswith("The original collection contains class labels but is not complete with pixel-level ground-truth masks.")
            and p.text.endswith("estimates on a verified subset.")
        ):
            # Keep first occurrence in 2.3; replace the duplicated one in 3.1 by checking neighbors is hard.
            # Mark duplicates by counting: we will fix by unique neighbor context later.
            pass

        if p.text.startswith("Table 7 compares three scores with those labels."):
            replace_para(
                p,
                "Table 7 compares three scores with those labels. The formula was not trained on the labels. "
                "The class-only model and the four-feature model were trained on the 150 training labels only. "
                "Adding area, obstruction, and relative depth raised kappa by about 0.02 against Fonseka and by less than 0.01 against Weerasinghe. "
                "Both learned scores remain slight. The formula kappa is 0.090 against Fonseka and -0.028 against Weerasinghe. "
                "The people agree with each other more than either agrees with the formula or with the learned model. "
                "The dashboard still shows the formula urgency. These labels did not replace it.",
            )

        if p.text.startswith("The team distinguishes completed experiments from planned research."):
            replace_para(
                p,
                "The team distinguishes completed experiments from planned research. "
                "In particular, SegMAN was part of the proposed research design but was not trained in the reported experiment. "
                "A Sri Lankan external test set and before/after repair pairs were also not available. "
                "Human urgency labels were collected and compared in Section 5.6; they did not replace the formula urgency used by the dashboard. "
                "These remaining gaps are therefore described as limitations or future work rather than as achievements.",
            )

    # Fix duplicated 3.1 opening: find second identical SAM paragraph and replace with audit intro
    seen_sam = False
    for p in doc.paragraphs:
        if p.text.startswith("The original collection contains class labels but is not complete with pixel-level ground-truth masks. SAM 2 was used"):
            if not seen_sam:
                # also fix "48 tests" -> "48 test images"
                replace_para(
                    p,
                    p.text.replace("48 tests.", "48 test images."),
                )
                seen_sam = True
            else:
                replace_para(
                    p,
                    "All 9,660 source files were opened and audited before the grouped split was frozen. "
                    "The steps below summarize the cleaning and leakage-control process used to obtain the official modelling set of 4,452 images.",
                )

    # Fix ViT role in model table
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells]
            if cells and cells[0] == "ViT-B/16":
                for cell in row.cells:
                    if cell.text.strip() == "Vision-language model":
                        cell.text = "Vision Transformer classifier"

    doc.save(OUT)
    print("saved", OUT)
    print("backup", BACKUP)


if __name__ == "__main__":
    main()
