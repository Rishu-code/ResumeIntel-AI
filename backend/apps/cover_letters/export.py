"""PDF and DOCX export of a cover letter (Phase 19). The body is written as entered: no new text."""

from __future__ import annotations

import io
import re
from xml.sax.saxutils import escape

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

FORMATS = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def _paragraphs(body: str) -> list[str]:
    return [part.strip() for part in re.split(r"\n\s*\n", body) if part.strip()]


def file_name(title: str, extension: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", title).strip("-").lower() or "cover-letter"
    return f"{slug[:60]}.{extension}"


def render_pdf(title: str, body: str) -> bytes:
    buffer = io.BytesIO()
    margin = 25 * mm
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
        title=title[:200],
    )
    styles = getSampleStyleSheet()
    flow: list = []
    for part in _paragraphs(body):
        flow.append(Paragraph(escape(part).replace("\n", "<br/>"), styles["BodyText"]))
        flow.append(Spacer(1, 4 * mm))
    if not flow:
        flow.append(Paragraph("", styles["BodyText"]))
    document.build(flow)
    return buffer.getvalue()


def render_docx(title: str, body: str) -> bytes:
    document = Document()
    document.core_properties.title = title[:200]
    for part in _paragraphs(body):
        paragraph = document.add_paragraph()
        lines = part.split("\n")
        for index, line in enumerate(lines):
            paragraph.add_run(line)
            if index < len(lines) - 1:
                paragraph.add_run().add_break()
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
