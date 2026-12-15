from pathlib import Path
from docx import Document

src = Path(r"c:\Users\User\Downloads\Viva_Script_Wimalasiri_IT25102543.docx")
out = Path(r"d:\PROJECTS\AIML NEW\reports\_wimalasiri_script_text.txt")
log = Path(r"d:\PROJECTS\AIML NEW\reports\_wimalasiri_script_log.txt")

try:
    if not src.exists():
        log.write_text(f"missing: {src}", encoding="utf-8")
        raise SystemExit(1)
    doc = Document(str(src))
    lines = []
    for para in doc.paragraphs:
        t = para.text.strip()
        if t:
            lines.append(t)
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            if any(cells):
                lines.append(" | ".join(cells))
    text = "\n\n".join(lines)
    out.write_text(text, encoding="utf-8")
    log.write_text(f"ok chars={len(text)} paras={len(doc.paragraphs)} tables={len(doc.tables)}", encoding="utf-8")
except Exception as exc:
    log.write_text(repr(exc), encoding="utf-8")
