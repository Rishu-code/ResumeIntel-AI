"""Validated output schema for a parsed resume.

Every extracted value is wrapped in Extracted, so consumers see a confidence score and the
evidence (page, bounding box, snippet) it came from. A field the document does not contain is
null with confidence 0 and an empty evidence list. Nothing is filled in from outside the document.
"""

from __future__ import annotations

import re
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
GITHUB_HOSTS = frozenset({"github.com", "www.github.com"})
LINKEDIN_HOSTS = frozenset({"linkedin.com", "www.linkedin.com"})


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    page: int | None = Field(default=None, ge=1)
    bbox: tuple[float, float, float, float] | None = None
    snippet: str = Field(default="", max_length=300)


class Extracted[T](BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: T | None = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence: list[Evidence] = Field(default_factory=list)


class ExperienceItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=200)
    company: str | None = Field(default=None, max_length=200)
    start: str | None = Field(default=None, max_length=40)
    end: str | None = Field(default=None, max_length=40)
    highlights: list[str] = Field(default_factory=list, max_length=50)


class EducationItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    institution: str | None = Field(default=None, max_length=200)
    degree: str | None = Field(default=None, max_length=200)
    start: str | None = Field(default=None, max_length=40)
    end: str | None = Field(default=None, max_length=40)
    details: list[str] = Field(default_factory=list, max_length=20)


class ProjectItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    url: str | None = Field(default=None, max_length=300)
    highlights: list[str] = Field(default_factory=list, max_length=30)

    @field_validator("url")
    @classmethod
    def _http_only(cls, value: str | None) -> str | None:
        return _validated_http_url(value)


class ContactDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Extracted[str] = Field(default_factory=lambda: Extracted[str]())
    email: Extracted[str] = Field(default_factory=lambda: Extracted[str]())
    phone: Extracted[str] = Field(default_factory=lambda: Extracted[str]())
    location: Extracted[str] = Field(default_factory=lambda: Extracted[str]())
    github_url: Extracted[str] = Field(default_factory=lambda: Extracted[str]())
    linkedin_url: Extracted[str] = Field(default_factory=lambda: Extracted[str]())
    portfolio_url: Extracted[str] = Field(default_factory=lambda: Extracted[str]())

    @field_validator("email")
    @classmethod
    def _valid_email(cls, value: Extracted[str]) -> Extracted[str]:
        if value.value is not None and not EMAIL_PATTERN.match(value.value):
            raise ValueError("email is not a valid address")
        return value

    @field_validator("phone")
    @classmethod
    def _valid_phone(cls, value: Extracted[str]) -> Extracted[str]:
        if value.value is not None:
            digits = re.sub(r"\D", "", value.value)
            if not 7 <= len(digits) <= 15:
                raise ValueError("phone must contain 7 to 15 digits")
        return value

    @field_validator("github_url")
    @classmethod
    def _github(cls, value: Extracted[str]) -> Extracted[str]:
        _require_host(value, GITHUB_HOSTS, "GitHub")
        return value

    @field_validator("linkedin_url")
    @classmethod
    def _linkedin(cls, value: Extracted[str]) -> Extracted[str]:
        _require_host(value, LINKEDIN_HOSTS, "LinkedIn")
        return value

    @field_validator("portfolio_url")
    @classmethod
    def _portfolio(cls, value: Extracted[str]) -> Extracted[str]:
        if value.value is not None:
            _validated_http_url(value.value)
        return value


class ParserInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: Literal["pdf", "docx", "txt"]
    page_count: int | None = None
    ocr_used: bool = False
    nlp_model: str | None = None


class ParsedResume(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contact: ContactDetails = Field(default_factory=ContactDetails)
    professional_summary: Extracted[str] = Field(default_factory=lambda: Extracted[str]())
    career_objective: Extracted[str] = Field(default_factory=lambda: Extracted[str]())
    technical_skills: Extracted[list[str]] = Field(default_factory=lambda: Extracted[list[str]]())
    soft_skills: Extracted[list[str]] = Field(default_factory=lambda: Extracted[list[str]]())
    experience: Extracted[list[ExperienceItem]] = Field(
        default_factory=lambda: Extracted[list[ExperienceItem]]()
    )
    education: Extracted[list[EducationItem]] = Field(
        default_factory=lambda: Extracted[list[EducationItem]]()
    )
    projects: Extracted[list[ProjectItem]] = Field(
        default_factory=lambda: Extracted[list[ProjectItem]]()
    )
    certifications: Extracted[list[str]] = Field(default_factory=lambda: Extracted[list[str]]())
    achievements: Extracted[list[str]] = Field(default_factory=lambda: Extracted[list[str]]())
    languages: Extracted[list[str]] = Field(default_factory=lambda: Extracted[list[str]]())
    sections_detected: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    parser: ParserInfo
    overall_confidence: float = Field(default=0.0, ge=0.0, le=1.0)


def _validated_http_url(value: str | None) -> str | None:
    if value is None:
        return None
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError("URL must use http or https")
    if re.search(r"[\s<>\"]", value):
        raise ValueError("URL contains characters that are not allowed")
    return value


def _require_host(value: Extracted[str], hosts: frozenset[str], label: str) -> None:
    if value.value is None:
        return
    _validated_http_url(value.value)
    host = (urlsplit(value.value).hostname or "").lower()
    if host not in hosts:
        raise ValueError(f"{label} URL must point to the {label} site")
