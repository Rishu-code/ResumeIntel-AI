"""Stable error codes for parsing. The frontend maps codes to plain messages, never raw errors."""

from __future__ import annotations

ERROR_MESSAGES: dict[str, str] = {
    "unsupported_format": "Upload a PDF, DOCX or TXT file.",
    "file_too_large": "That file is larger than the upload limit.",
    "empty_file": "That file is empty. Choose a different file.",
    "corrupted_document": "The file could not be opened. It may be damaged. Upload a new copy.",
    "password_protected": (
        "This file is password protected. Remove the password, then upload it again."
    ),
    "scanned_document": (
        "This PDF has no text layer, so it looks scanned. Scanned files cannot be read on this "
        "server. Upload a text-based PDF or a DOCX file."
    ),
    "empty_document": "No readable text was found in this file.",
    "too_many_pages": "This document has more pages than the parser accepts.",
    "document_too_large": "This document holds too much text or data to parse safely.",
    "unsupported_encoding": "This text file is not UTF-8 or Windows-1252 text.",
    "parse_timeout": "Parsing took too long and was stopped. Try a smaller file.",
    "parse_failed": "The file could not be parsed. Try again later.",
    "queue_unavailable": "Parsing is temporarily unavailable. Try again later.",
    "file_missing": "The original file is no longer stored. Upload the resume again.",
    "not_parsed": "This resume has not been parsed yet. Parse it first.",
    "parse_in_progress": "A parse is already running for this resume. Wait for it to finish.",
    "resume_deleted": "This resume has been deleted.",
}


class ResumeParseError(Exception):
    """A parsing failure with a code the API and the frontend can act on."""

    def __init__(self, code: str, message: str | None = None) -> None:
        self.code = code
        self.message = message or ERROR_MESSAGES.get(code, ERROR_MESSAGES["parse_failed"])
        super().__init__(self.code)
