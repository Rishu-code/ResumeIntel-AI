"""Generates synthetic resume files for parser tests.

Every name, email, phone number and URL below is fictional. Phone numbers use the 555-01xx range
and emails use the example.test domain. The document properties are marked [SYNTHETIC].

Run from backend/:  uv run python scripts/make_synthetic_resumes.py
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pymupdf
from docx import Document
from docx.shared import Pt

OUT = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "resumes"
SYNTH = "[SYNTHETIC] test data"

CONTACT = (
    "Sample Candidate\n"
    "sample.candidate@example.test | +1 555 010 0100 | Springfield, Testland\n"
    "github.com/sample-candidate | linkedin.com/in/sample-candidate"
)
SUMMARY = (
    "Synthetic profile of a software engineer with five years of experience in Python "
    "and data pipelines."
)
EXPERIENCE = [
    "Software Engineer at Example Analytics  Jan 2021 - Present",
    "- Built REST APIs with Django and PostgreSQL.",
    "- Reduced batch job runtime by 40 percent using Celery.",
    "Data Analyst, Sample Labs | 2018 - 2020",
    "- Produced weekly dashboards for operations.",
]
EDUCATION = ["B.Sc. Computer Science, Example University, 2014 - 2018"]
SKILLS = "Python, Django, PostgreSQL, Docker, Git"
SOFT = "Communication, Teamwork"
CERTS = ["AWS Certified Developer - Associate (2023)"]
LANGS = "English (Native), Spanish (Basic)"


def box_height(text: str, chars_per_line: int = 42, line_height: float = 14.0) -> float:
    """Estimate the height a wrapped text box needs, so no text is clipped."""
    lines = sum(max(1, -(-len(line) // chars_per_line)) for line in text.splitlines() or [""])
    return 12 + line_height * lines


def write(name: str, data: bytes) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_bytes(data)


def pdf_bytes(doc: pymupdf.Document) -> bytes:
    doc.set_metadata({"title": SYNTH, "author": SYNTH})
    return doc.tobytes()


def single_column_pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    y = 40
    page.insert_textbox(pymupdf.Rect(40, y, 555, y + 60), CONTACT, fontsize=10)
    y += 70
    for heading, body in [
        ("PROFESSIONAL SUMMARY", SUMMARY),
        ("EXPERIENCE", "\n".join(EXPERIENCE)),
        ("EDUCATION", "\n".join(EDUCATION)),
        ("SKILLS", SKILLS),
        ("SOFT SKILLS", SOFT),
        ("CERTIFICATIONS", "\n".join(CERTS)),
        ("LANGUAGES", LANGS),
    ]:
        page.insert_text((40, y + 12), heading, fontsize=12)
        height = box_height(body, chars_per_line=95)
        page.insert_textbox(pymupdf.Rect(40, y + 18, 555, y + 18 + height), body, fontsize=10)
        y += 30 + height
    return pdf_bytes(doc)


def two_column_pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_textbox(pymupdf.Rect(40, 30, 555, 80), "Sample Candidate", fontsize=20)
    left = [
        ("Contact", "sample.candidate@example.test\n+1 555 010 0100\nSpringfield, Testland"),
        ("Links", "github.com/sample-candidate\nlinkedin.com/in/sample-candidate"),
        ("Skills", SKILLS),
        ("Languages", LANGS),
    ]
    right = [
        ("Professional summary", SUMMARY),
        ("Experience", "\n".join(EXPERIENCE)),
        ("Education", "\n".join(EDUCATION)),
    ]
    for column_x, items in ((40, left), (320, right)):
        y = 100
        for heading, body in items:
            text = f"{heading.upper()}\n{body}"
            height = box_height(text)
            page.insert_textbox(
                pymupdf.Rect(column_x, y, column_x + 235, y + height),
                text,
                fontsize=10,
            )
            y += height + 14
    return pdf_bytes(doc)


def resume_docx() -> bytes:
    document = Document()
    document.core_properties.title = SYNTH
    document.core_properties.author = SYNTH
    style = document.styles["Normal"]
    style.font.size = Pt(10)
    document.add_heading("Sample Candidate", level=1)
    document.add_paragraph(
        "sample.candidate@example.test | +1 555 010 0100 | Springfield, Testland"
    )
    document.add_paragraph("github.com/sample-candidate | linkedin.com/in/sample-candidate")
    document.add_heading("Professional Summary", level=2)
    document.add_paragraph(SUMMARY)
    document.add_heading("Experience", level=2)
    document.add_paragraph("Software Engineer at Example Analytics  Jan 2021 - Present")
    document.add_paragraph("Built REST APIs with Django and PostgreSQL.", style="List Bullet")
    document.add_paragraph(
        "Reduced batch job runtime by 40 percent using Celery.", style="List Bullet"
    )
    document.add_paragraph("Data Analyst, Sample Labs | 2018 - 2020")
    document.add_paragraph("Produced weekly dashboards for operations.", style="List Bullet")
    document.add_heading("Education", level=2)
    for line in EDUCATION:
        document.add_paragraph(line)
    document.add_heading("Skills", level=2)
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Technical"
    table.cell(0, 1).text = SKILLS
    table.cell(1, 0).text = "Soft"
    table.cell(1, 1).text = SOFT
    document.add_heading("Certifications", level=2)
    for line in CERTS:
        document.add_paragraph(line)
    document.add_heading("Languages", level=2)
    document.add_paragraph(LANGS)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def resume_txt() -> bytes:
    text = "\n".join(
        [
            CONTACT,
            "",
            "SUMMARY",
            SUMMARY,
            "",
            "EXPERIENCE",
            *EXPERIENCE,
            "",
            "EDUCATION",
            *EDUCATION,
            "",
            f"Skills: {SKILLS}",
            f"Soft skills: {SOFT}",
            "",
            "CERTIFICATIONS",
            *CERTS,
            "",
            "LANGUAGES",
            LANGS,
        ]
    )
    return text.encode("utf-8")


def sparse_txt() -> bytes:
    return b"Sample Candidate\nsample.candidate@example.test\n+1 555 010 0100\n"


def encrypted_pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Sample Candidate\nEncrypted synthetic resume", fontsize=12)
    return doc.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw="synthetic-user-pw",
        owner_pw="synthetic-owner-pw",
    )


def scanned_pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    pixmap = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 400, 300), False)
    pixmap.set_rect(pixmap.irect, (255,))
    page.insert_image(pymupdf.Rect(40, 40, 440, 340), pixmap=pixmap)
    return pdf_bytes(doc)


def corrupted_docx() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
    return buffer.getvalue()


def main() -> None:
    write("synthetic_single_column.pdf", single_column_pdf())
    write("synthetic_two_column.pdf", two_column_pdf())
    write("synthetic_resume.docx", resume_docx())
    write("synthetic_resume.txt", resume_txt())
    write("synthetic_sparse.txt", sparse_txt())
    write("synthetic_encrypted.pdf", encrypted_pdf())
    write("synthetic_scanned.pdf", scanned_pdf())
    write("synthetic_corrupted.pdf", b"%PDF-1.4\n%garbage-not-a-real-document\x00\xff\xfe")
    write("synthetic_corrupted.docx", corrupted_docx())
    write("synthetic_whitespace.txt", b"   \n\n\t \n")
    print(f"wrote fixtures to {OUT}")  # noqa: T201 - command-line output


if __name__ == "__main__":
    main()
