"""Resume document parsing: upload checks, text extraction, section detection and fields.

Document content is untrusted. Nothing here executes content, fetches URLs found in a document,
or stores text outside the parse result. Every error is a ResumeParseError with a stable code.
"""
