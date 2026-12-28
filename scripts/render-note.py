from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

ROOT = Path(__file__).resolve().parents[1]
SUBMISSION = ROOT / "submission"
lines = (SUBMISSION / "design-note.md").read_text(encoding="utf-8").splitlines()
ink = colors.HexColor("#23362B")
green = colors.HexColor("#234F3E")
styles = {
    "tag": ParagraphStyle("tag", fontName="Helvetica-Bold", fontSize=10, leading=14, textColor=green),
    "title": ParagraphStyle("title", fontName="Times-Bold", fontSize=35, leading=39, textColor=ink),
    "heading": ParagraphStyle("heading", fontName="Times-Bold", fontSize=17, leading=21, textColor=green, spaceBefore=13, spaceAfter=4),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=10.4, leading=15.1, textColor=ink),
}


def decorate(canvas, _doc):
    width, height = A4
    canvas.setFillColor(colors.HexColor("#F9F8F2"))
    canvas.rect(0, 0, width, height, fill=1, stroke=0)
    canvas.setFillColor(green)
    canvas.rect(0, height - 9, width, 9, fill=1, stroke=0)
    canvas.setStrokeColor(colors.HexColor("#CCD7CB"))
    canvas.line(48, 49, width - 48, 49)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(48, 34, "CARESIM AI  /  HEALTHCARE COMMUNICATION PRACTICE")
    canvas.drawRightString(width - 48, 34, "1")


story = [
    Paragraph("CARESIM AI", styles["tag"]),
    Paragraph("Design note", styles["title"]),
    Spacer(1, 12),
]
for line in lines[1:]:
    if line.startswith("## "):
        story.append(Paragraph(escape(line[3:]), styles["heading"]))
    elif line:
        body = escape(line).replace("**Objective.**", "<b>Objective.</b>")
        story.append(Paragraph(body, styles["body"]))
doc = SimpleDocTemplate(str(SUBMISSION / "design-note.pdf"), pagesize=A4, title="CareSim AI Design Note",
                        leftMargin=48, rightMargin=48, topMargin=45, bottomMargin=60)
doc.build(story, onFirstPage=decorate, onLaterPages=decorate)
