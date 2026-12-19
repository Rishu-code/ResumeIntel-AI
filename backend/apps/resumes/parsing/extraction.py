"""Text extraction for PDF, DOCX and TXT.

Output keeps page numbers and bounding boxes where the format provides them (PDF). DOCX has no
reliable page positions, so its page number and bounding boxes are left empty rather than guessed.
"""

from __future__ import annotations

import io
import logging
import zipfile
from dataclasses import dataclass, field
from typing import Any

from django.conf import settings

from apps.resumes.parsing.errors import ResumeParseError

logger = logging.getLogger(__name__)

BBox = tuple[float, float, float, float]
OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
MAX_UNCOMPRESSED_BYTES = 30 * 1024 * 1024
MAX_COMPRESSION_RATIO = 100
_NARROW_FRACTION = 0.55  # a block narrower than this share of the page width is column text
_SPLIT_FRACTION = 0.45  # narrow blocks starting left of this are the left column


@dataclass
class TextBlock:
    text: str
    bbox: BBox | None = None
    column: int | None = None  # 0 = left, 1 = right, None = not part of a detected column layout


@dataclass
class PageContent:
    number: int | None
    width: float | None
    height: float | None
    blocks: list[TextBlock] = field(default_factory=list)


@dataclass
class ExtractedDocument:
    fmt: str
    pages: list[PageContent]
    ocr_used: bool = False
    warnings: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(
            line for page in self.pages for block in page.blocks for line in block.text.splitlines()
        ).strip()

    @property
    def page_count(self) -> int | None:
        return len(self.pages) if self.fmt == "pdf" else None

    def as_json(self) -> list[dict[str, Any]]:
        return [
            {
                "number": page.number,
                "width": page.width,
                "height": page.height,
                "blocks": [
                    {
                        "text": block.text,
                        "bbox": list(block.bbox) if block.bbox else None,
                        "column": block.column,
                    }
                    for block in page.blocks
                ],
            }
            for page in self.pages
        ]


def extract(data: bytes, fmt: str) -> ExtractedDocument:
    if fmt == "pdf":
        return extract_pdf(data)
    if fmt == "docx":
        return extract_docx(data)
    if fmt == "txt":
        return extract_txt(data)
    raise ResumeParseError("unsupported_format")


# --- PDF -----------------------------------------------------------------------------------------


def order_blocks(raw: list[tuple[Any, ...]], width: float) -> tuple[list[TextBlock], bool]:
    """Put text blocks in reading order. Returns (blocks, multi_column_detected).

    A page is treated as two-column only when at least two narrow blocks start in each half.
    Full-width blocks keep their vertical position relative to the column region. This is a
    heuristic: unusual layouts may still come out in an imperfect order.
    """
    items = [
        TextBlock(text=str(b[4]).strip(), bbox=(float(b[0]), float(b[1]), float(b[2]), float(b[3])))
        for b in raw
        if str(b[4]).strip()
    ]
    if not items or width <= 0:
        return items, False

    narrow = [b for b in items if b.bbox and (b.bbox[2] - b.bbox[0]) < width * _NARROW_FRACTION]
    left = [b for b in narrow if b.bbox and b.bbox[0] < width * _SPLIT_FRACTION]
    right = [b for b in narrow if b.bbox and b.bbox[0] >= width * _SPLIT_FRACTION]
    multi_column = len(left) >= 2 and len(right) >= 2

    if not multi_column:
        ordered = sorted(
            items, key=lambda b: (b.bbox[1] if b.bbox else 0, b.bbox[0] if b.bbox else 0)
        )
        return ordered, False

    region_top = min(b.bbox[1] for b in left + right if b.bbox)
    region_bottom = max(b.bbox[3] for b in left + right if b.bbox)
    taken = {id(b) for b in left + right}
    wide = [b for b in items if id(b) not in taken]
    before = sorted((b for b in wide if b.bbox and b.bbox[1] < region_top), key=_y_then_x)
    after = sorted((b for b in wide if b.bbox and b.bbox[1] >= region_top), key=_y_then_x)
    # Full-width blocks that sit inside the column region are placed after the columns.
    after = [b for b in after if b.bbox and b.bbox[1] >= region_bottom] + [
        b for b in after if b.bbox and b.bbox[1] < region_bottom
    ]
    for block in left:
        block.column = 0
    for block in right:
        block.column = 1
    ordered = before + sorted(left, key=_y_then_x) + sorted(right, key=_y_then_x) + after
    return ordered, True


def _y_then_x(block: TextBlock) -> tuple[float, float]:
    return (block.bbox[1], block.bbox[0]) if block.bbox else (0.0, 0.0)


def _ocr_page(page: Any) -> list[tuple[Any, ...]]:
    """OCR fallback. Only runs when RESUME_OCR_ENABLED is set and the server has Tesseract."""
    textpage = page.get_textpage_ocr(language="eng", full=True)
    return page.get_text("blocks", textpage=textpage)


def extract_pdf(data: bytes) -> ExtractedDocument:
    import pymupdf

    max_pages = settings.RESUME_MAX_PAGES
    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:  # PyMuPDF raises several types for damaged files
        raise ResumeParseError("corrupted_document") from exc

    with document:
        if document.needs_pass:
            raise ResumeParseError("password_protected")
        if document.page_count == 0:
            raise ResumeParseError("empty_document")
        if document.page_count > max_pages:
            raise ResumeParseError("too_many_pages")

        pages: list[PageContent] = []
        warnings: list[str] = []
        ocr_used = False
        image_only_pages = 0
        multi_column_pages = 0

        for index, page in enumerate(document, start=1):
            try:
                raw = page.get_text("blocks")
                text_blocks = [b for b in raw if b[6] == 0 and str(b[4]).strip()]
                if not text_blocks and page.get_images():
                    if not settings.RESUME_OCR_ENABLED:
                        image_only_pages += 1
                        continue
                    try:
                        raw = _ocr_page(page)
                        ocr_used = True
                    except Exception as exc:  # Tesseract missing or failed on this page
                        logger.warning("OCR failed on page %s: %s", index, type(exc).__name__)
                        image_only_pages += 1
                        continue
                width = float(page.rect.width)
                blocks, multi = order_blocks([b for b in raw if b[6] == 0], width)
            except ResumeParseError:
                raise
            except Exception as exc:
                logger.warning("PDF page %s could not be read: %s", index, type(exc).__name__)
                raise ResumeParseError("corrupted_document") from exc

            if multi:
                multi_column_pages += 1
            pages.append(
                PageContent(
                    number=index,
                    width=width,
                    height=float(page.rect.height),
                    blocks=blocks,
                )
            )

    if multi_column_pages:
        warnings.append("multi_column_layout_detected")
    if ocr_used:
        warnings.append("ocr_used_text_may_contain_errors")
    if image_only_pages:
        warnings.append("image_only_pages_skipped")

    has_text = any(page.blocks for page in pages)
    if not has_text:
        if image_only_pages:
            raise ResumeParseError("scanned_document")
        raise ResumeParseError("empty_document")
    return ExtractedDocument(fmt="pdf", pages=pages, ocr_used=ocr_used, warnings=warnings)


# --- DOCX ----------------------------------------------------------------------------------------


def _check_docx_archive(data: bytes) -> None:
    """Reject archives that expand to too much data (zip bombs) before python-docx reads them."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = set(archive.namelist())
            if "word/document.xml" not in names:
                raise ResumeParseError("corrupted_document")
            total = 0
            for info in archive.infolist():
                total += info.file_size
                if (
                    info.compress_size
                    and info.file_size / info.compress_size > MAX_COMPRESSION_RATIO
                ):
                    raise ResumeParseError("document_too_large")
            if total > MAX_UNCOMPRESSED_BYTES:
                raise ResumeParseError("document_too_large")
    except zipfile.BadZipFile as exc:
        raise ResumeParseError("corrupted_document") from exc


def extract_docx(data: bytes) -> ExtractedDocument:
    from docx import Document
    from docx.oxml.ns import qn

    if data[: len(OLE_MAGIC)] == OLE_MAGIC:
        # Encrypted Office files are stored in this container, so treat them as protected.
        raise ResumeParseError("password_protected")
    _check_docx_archive(data)

    try:
        document = Document(io.BytesIO(data))
    except Exception as exc:  # python-docx raises several types for damaged packages
        raise ResumeParseError("corrupted_document") from exc

    blocks: list[TextBlock] = []
    body = document.element.body
    for child in body.iterchildren():
        tag = child.tag
        if tag == qn("w:p"):
            text = "".join(node.text or "" for node in child.iter(qn("w:t"))).strip()
            if text:
                blocks.append(TextBlock(text=text))
        elif tag == qn("w:tbl"):
            for row in child.iter(qn("w:tr")):
                cells = []
                for cell in row.iter(qn("w:tc")):
                    cell_text = " ".join(
                        "".join(node.text or "" for node in para.iter(qn("w:t"))).strip()
                        for para in cell.iter(qn("w:p"))
                    ).strip()
                    if cell_text:
                        cells.append(cell_text)
                if cells:
                    blocks.append(TextBlock(text=" | ".join(cells)))

    if not blocks:
        raise ResumeParseError("empty_document")
    return ExtractedDocument(fmt="docx", pages=[PageContent(None, None, None, blocks)])


# --- TXT -----------------------------------------------------------------------------------------


def extract_txt(data: bytes) -> ExtractedDocument:
    if b"\x00" in data:
        raise ResumeParseError("unsupported_format")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = data.decode("cp1252")
        except UnicodeDecodeError as exc:
            raise ResumeParseError("unsupported_encoding") from exc

    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        raise ResumeParseError("empty_document")
    blocks = [
        TextBlock(text=paragraph.strip()) for paragraph in text.split("\n\n") if paragraph.strip()
    ]
    return ExtractedDocument(fmt="txt", pages=[PageContent(None, None, None, blocks)])
