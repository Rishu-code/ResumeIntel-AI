"""Parser tests run against synthetic resume files in tests/fixtures/resumes (all fictional data).

Each test checks one behaviour: a field that exists is extracted with evidence, a field that does
not exist is left null, and a damaged or protected file is reported with its error code.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from typing import Any

import pymupdf
import pytest
from django.test import override_settings
from pydantic import ValidationError

from apps.resumes.parsing.errors import ResumeParseError
from apps.resumes.parsing.pipeline import parse_document
from apps.resumes.parsing.schemas import ContactDetails
from apps.resumes.parsing.upload_checks import check_upload, sanitize_display_name

FIXTURES = Path(__file__).parent / "fixtures" / "resumes"


def load(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def parse_fixture(name: str) -> Any:
    return parse_document(load(name), Path(name).suffix[1:])


def raises_code(fn: Any, *args: Any) -> str:
    with pytest.raises(ResumeParseError) as excinfo:
        fn(*args)
    return excinfo.value.code


# --- extraction of valid resumes ---------------------------------------------------------------


def test_single_column_pdf_extracts_contact_sections_and_bullets() -> None:
    parsed = parse_fixture("synthetic_single_column.pdf").parsed
    assert parsed.contact.name.value == "Sample Candidate"
    assert parsed.contact.email.value == "sample.candidate@example.test"
    assert parsed.contact.phone.value == "+1 555 010 0100"
    assert parsed.contact.github_url.value == "https://github.com/sample-candidate"
    assert parsed.contact.linkedin_url.value == "https://linkedin.com/in/sample-candidate"
    assert parsed.contact.location.value == "Springfield, Testland"
    assert "experience" in parsed.sections_detected
    assert parsed.experience.value is not None
    first = parsed.experience.value[0]
    assert (first.title, first.company, first.start, first.end) == (
        "Software Engineer",
        "Example Analytics",
        "Jan 2021",
        "Present",
    )
    assert len(first.highlights) == 2
    assert parsed.technical_skills.value == ["Python", "Django", "PostgreSQL", "Docker", "Git"]
    assert parsed.soft_skills.value == ["Communication", "Teamwork"]
    assert parsed.parser.page_count == 1


def test_pdf_evidence_keeps_page_number_and_bounding_box() -> None:
    parsed = parse_fixture("synthetic_single_column.pdf").parsed
    evidence = parsed.contact.email.evidence
    assert evidence and evidence[0].page == 1
    assert evidence[0].bbox is not None
    assert len(evidence[0].bbox) == 4


def test_docx_extracts_table_skills_without_label_cells() -> None:
    parsed = parse_fixture("synthetic_resume.docx").parsed
    assert parsed.contact.name.value == "Sample Candidate"
    assert parsed.technical_skills.value == ["Python", "Django", "PostgreSQL", "Docker", "Git"]
    assert "Technical" not in (parsed.technical_skills.value or [])
    assert parsed.education.value[0].institution == "Example University"
    assert parsed.education.value[0].degree == "B.Sc. Computer Science"
    # DOCX has no page positions, so page numbers are not invented.
    assert parsed.contact.email.evidence[0].page is None


def test_txt_reads_inline_skill_headings() -> None:
    parsed = parse_fixture("synthetic_resume.txt").parsed
    assert parsed.technical_skills.value == ["Python", "Django", "PostgreSQL", "Docker", "Git"]
    assert parsed.soft_skills.value == ["Communication", "Teamwork"]
    assert parsed.parser.format == "txt"


def test_two_column_pdf_is_detected_and_read_in_column_order() -> None:
    outcome = parse_fixture("synthetic_two_column.pdf")
    parsed = outcome.parsed
    assert "multi_column_layout_detected" in parsed.warnings
    assert parsed.contact.name.value == "Sample Candidate"
    assert parsed.experience.value[0].start == "Jan 2021"
    assert parsed.experience.value[0].end == "Present"
    assert parsed.education.value is not None


# --- missing data is reported, not invented ----------------------------------------------------


def test_sparse_resume_leaves_missing_sections_null_and_warns() -> None:
    parsed = parse_fixture("synthetic_sparse.txt").parsed
    assert parsed.contact.name.value == "Sample Candidate"
    assert parsed.experience.value is None
    assert parsed.education.value is None
    assert parsed.technical_skills.value is None
    assert parsed.projects.value is None
    assert "missing_section:experience" in parsed.warnings
    assert "missing_section:education" in parsed.warnings
    assert "no_sections_detected" in parsed.warnings
    assert parsed.overall_confidence < 0.4


def test_absent_links_are_null_not_guessed() -> None:
    parsed = parse_fixture("synthetic_sparse.txt").parsed
    assert parsed.contact.github_url.value is None
    assert parsed.contact.linkedin_url.value is None
    assert parsed.contact.portfolio_url.value is None


# --- rejected documents ------------------------------------------------------------------------


def test_password_protected_pdf_is_reported() -> None:
    assert (
        raises_code(parse_document, load("synthetic_encrypted.pdf"), "pdf") == "password_protected"
    )


def test_scanned_pdf_without_ocr_is_reported_as_scanned() -> None:
    assert raises_code(parse_document, load("synthetic_scanned.pdf"), "pdf") == "scanned_document"


def test_corrupted_pdf_is_reported() -> None:
    assert (
        raises_code(parse_document, load("synthetic_corrupted.pdf"), "pdf") == "corrupted_document"
    )


def test_corrupted_docx_is_reported() -> None:
    assert (
        raises_code(parse_document, load("synthetic_corrupted.docx"), "docx")
        == "corrupted_document"
    )


def test_whitespace_only_txt_is_empty_document() -> None:
    assert raises_code(parse_document, load("synthetic_whitespace.txt"), "txt") == "empty_document"


def test_binary_content_in_txt_is_unsupported() -> None:
    assert raises_code(parse_document, b"\x89PNG\x00\x00binary", "txt") == "unsupported_format"


def test_non_text_bytes_in_txt_are_unsupported_encoding() -> None:
    assert raises_code(parse_document, b"\x81\x8d\x8f\x90\x9d", "txt") == "unsupported_encoding"


def test_pdf_page_limit_is_enforced() -> None:
    doc = pymupdf.open()
    doc.new_page()
    doc.new_page()
    data = doc.tobytes()
    with override_settings(RESUME_MAX_PAGES=1):
        assert raises_code(parse_document, data, "pdf") == "too_many_pages"


def test_docx_zip_bomb_is_rejected_before_parsing() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", b"\x00" * (20 * 1024 * 1024))
    assert raises_code(parse_document, buffer.getvalue(), "docx") == "document_too_large"


# --- upload checks -----------------------------------------------------------------------------


def test_upload_accepts_matching_signature() -> None:
    assert (
        check_upload(
            name="cv.pdf", declared_content_type="application/pdf", size=10, head=b"%PDF-1.7"
        )
        == "pdf"
    )


@pytest.mark.parametrize(
    ("name", "content_type", "size", "head", "code"),
    [
        ("cv.png", "image/png", 10, b"%PDF-1.7", "unsupported_format"),
        ("cv.pdf", "image/png", 10, b"%PDF-1.7", "unsupported_format"),
        ("cv.pdf", "application/pdf", 0, b"", "empty_file"),
        ("cv.pdf", "application/pdf", 10, b"<html>", "unsupported_format"),
        ("cv.docx", "application/pdf", 10, b"%PDF-1.7", "unsupported_format"),
        ("cv.txt", "text/plain", 10, b"abc\x00def", "unsupported_format"),
    ],
)
def test_upload_rejects_bad_files(
    name: str, content_type: str, size: int, head: bytes, code: str
) -> None:
    with pytest.raises(ResumeParseError) as excinfo:
        check_upload(name=name, declared_content_type=content_type, size=size, head=head)
    assert excinfo.value.code == code


def test_upload_rejects_files_over_the_size_limit() -> None:
    with (
        override_settings(RESUME_MAX_UPLOAD_BYTES=1024),
        pytest.raises(ResumeParseError) as excinfo,
    ):
        check_upload(
            name="cv.pdf", declared_content_type="application/pdf", size=2048, head=b"%PDF-1.7"
        )
    assert excinfo.value.code == "file_too_large"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("../../etc/passwd.pdf", "passwd.pdf"),
        ("C:\\Users\\me\\My CV.docx", "My CV.docx"),
        ("bad\x00\x1fname.txt", "badname.txt"),
        ("..", "resume"),
        ("", "resume"),
    ],
)
def test_display_names_are_reduced_to_safe_text(raw: str, expected: str) -> None:
    assert sanitize_display_name(raw) == expected


# --- output schema -----------------------------------------------------------------------------


def test_schema_rejects_invalid_contact_details() -> None:
    from apps.resumes.parsing.schemas import Extracted

    with pytest.raises(ValidationError):
        ContactDetails(email=Extracted[str](value="not-an-email", confidence=0.5))
    with pytest.raises(ValidationError):
        ContactDetails(phone=Extracted[str](value="12", confidence=0.5))
    with pytest.raises(ValidationError):
        ContactDetails(
            linkedin_url=Extracted[str](value="https://example.test/in/x", confidence=0.5)
        )
    with pytest.raises(ValidationError):
        ContactDetails(portfolio_url=Extracted[str](value="javascript:alert(1)", confidence=0.5))


def test_schema_rejects_unknown_keys() -> None:
    from apps.resumes.parsing.schemas import ParsedResume

    with pytest.raises(ValidationError):
        ParsedResume(
            parser={"format": "txt"},
            unexpected_field=1,  # type: ignore[call-arg]
        )
