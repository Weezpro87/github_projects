#!/usr/bin/env python3
"""Rebuild Wayne Johnson's one-page resume as PDF and DOCX.

Usage (from the resume/ folder):
    pip install -r requirements.txt
    python3 build_resume.py

Reads:
    resume_data.json      the one-page content (safe for the public repo)
    contact.local.json    your email/phone (optional, never committed)
Writes:
    output/Wayne_Johnson_Resume.pdf
    output/Wayne_Johnson_Resume.docx
"""
import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
ACCENT = "#1F3A5F"
BASE = "Wayne_Johnson_Resume"


def load():
    data = json.loads((HERE / "resume_data.json").read_text(encoding="utf-8"))
    data["experience"] = [j for j in data["experience"] if not j.get("draft")]
    contact_file = HERE / "contact.local.json"
    contact = {}
    if contact_file.exists():
        contact = json.loads(contact_file.read_text(encoding="utf-8"))
    else:
        print("Note: no contact.local.json found, so the resume has no email/phone.\n"
              "      Copy contact.example.json to contact.local.json and fill it in.")
    data["contact_line"] = "  |  ".join(v for v in (contact.get("email"), contact.get("phone"),
                                                     contact.get("location")) if v)
    return data


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------------------------------------------------------- PDF
def build_pdf(d, size):
    s = lambda n: n * size  # scale every font size together
    name = ParagraphStyle("name", fontName="Helvetica-Bold", fontSize=s(20), leading=s(24),
                          alignment=TA_CENTER, textColor=HexColor(ACCENT))
    small_c = ParagraphStyle("sc", fontName="Helvetica", fontSize=s(9.5), leading=s(12), alignment=TA_CENTER)
    head = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=s(11), leading=s(14),
                          textColor=HexColor(ACCENT), spaceBefore=s(6))
    job = ParagraphStyle("j", fontName="Helvetica-Bold", fontSize=s(10), leading=s(12.5), spaceBefore=s(4))
    body = ParagraphStyle("b", fontName="Helvetica", fontSize=s(9.5), leading=s(12))

    story = [Paragraph(esc(d["name"]), name), Paragraph(esc(d["headline"]), small_c)]
    if d["contact_line"]:
        story.append(Paragraph(esc(d["contact_line"]), small_c))
    rule = lambda: HRFlowable(width="100%", thickness=0.8, color=HexColor(ACCENT), spaceBefore=2, spaceAfter=3)

    story += [Spacer(1, s(4)), Paragraph("SUMMARY", head), rule(), Paragraph(esc(d["summary"]), body),
              Paragraph("EXPERIENCE", head), rule()]
    for j in d["experience"]:
        story.append(Paragraph(f"{esc(j['title'])} | {esc(j['company'])}"
                               f"<font name='Helvetica' color='#555555'>  ·  {esc(j['dates'])}</font>", job))
        story.append(ListFlowable([ListItem(Paragraph(esc(b), body), leftIndent=s(10)) for b in j["bullets"]],
                                  bulletType="bullet", start="•", leftIndent=s(10), bulletFontSize=s(8)))
    story += [Paragraph("EDUCATION", head), rule(), Paragraph(esc(d["education"]), body),
              Paragraph("CERTIFICATIONS &amp; TRAINING", head), rule(), Paragraph(esc(d["certifications"]), body)]

    path = OUT / f"{BASE}.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch,
                            topMargin=0.5 * inch, bottomMargin=0.5 * inch,
                            title=f"{d['name']} Resume", author=d["name"])
    doc.build(story)
    return path, doc.page


def build_pdf_one_page(d):
    """Shrink the type a little at a time until everything fits on one page."""
    size = 1.0
    while True:
        path, pages = build_pdf(d, size)
        if pages <= 1 or size <= 0.8:
            if pages > 1:
                print("Warning: PDF is still more than one page. Trim bullets in resume_data.json.")
            return path
        size -= 0.03


# ---------------------------------------------------------------- DOCX
def build_docx(d):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.left_margin = sec.right_margin = Inches(0.6)
    sec.top_margin = sec.bottom_margin = Inches(0.5)
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = "Calibri", Pt(10)
    normal.paragraph_format.space_after = Pt(0)
    accent = RGBColor.from_string(ACCENT[1:])

    def para(text="", bold=False, size=10, color=None, center=False, before=0):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(before)
        if center:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text)
        r.bold, r.font.size = bold, Pt(size)
        if color:
            r.font.color.rgb = color
        return p

    def heading(text):
        p = para(text, bold=True, size=11.5, color=accent, before=6)
        border = p._p.get_or_add_pPr()
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        bdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        for k, v in (("val", "single"), ("sz", "6"), ("space", "1"), ("color", ACCENT[1:])):
            bottom.set(qn(f"w:{k}"), v)
        bdr.append(bottom)
        border.append(bdr)

    para(d["name"], bold=True, size=20, color=accent, center=True)
    para(d["headline"], size=10, center=True)
    if d["contact_line"]:
        para(d["contact_line"], size=10, center=True)
    heading("SUMMARY")
    para(d["summary"])
    heading("EXPERIENCE")
    for j in d["experience"]:
        p = para(f"{j['title']} | {j['company']}", bold=True, size=10.5, before=4)
        r = p.add_run(f"  ·  {j['dates']}")
        r.font.size, r.font.color.rgb = Pt(10), RGBColor(0x55, 0x55, 0x55)
        for b in j["bullets"]:
            doc.add_paragraph(b, style="List Bullet")
    heading("EDUCATION")
    para(d["education"])
    heading("CERTIFICATIONS & TRAINING")
    para(d["certifications"])

    path = OUT / f"{BASE}.docx"
    doc.save(path)
    return path


def main():
    OUT.mkdir(exist_ok=True)
    d = load()
    for p in (build_pdf_one_page(d), build_docx(d)):
        print("Built", p.relative_to(HERE))
    return 0


if __name__ == "__main__":
    sys.exit(main())
