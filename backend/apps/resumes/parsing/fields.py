"""Field extraction: contact details, summary, skills, experience, education, projects and lists.

Rules:
- A value is only returned when the document contains it. Missing data is null with confidence 0.
- Confidence reflects the method: a labelled section or a validated pattern scores higher than a
  heuristic guess, and a guess made without the NLP model scores lower still.
- Each value carries evidence (page, bounding box, snippet) where the source line is known.
"""

from __future__ import annotations

import re
from typing import Any

from apps.resumes.parsing.extraction import ExtractedDocument
from apps.resumes.parsing.schemas import (
    EMAIL_PATTERN,
    ContactDetails,
    EducationItem,
    Evidence,
    ExperienceItem,
    Extracted,
    ParsedResume,
    ParserInfo,
    ProjectItem,
)
from apps.resumes.parsing.sections import Line, Section

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
AT_TOKEN_RE = re.compile(r"\S*@\S*")
PHONE_RE = re.compile(r"(?<![\w/])\+?\(?\d[\d ()./-]{6,}\d(?![\w/])")
URL_RE = re.compile(
    r"(?:https?://|www\.)[^\s,;|)>\]]+|(?:github\.com|linkedin\.com)/[^\s,;|)>\]]+",
    re.IGNORECASE,
)
MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
DATE_TOKEN = rf"(?:{MONTH}\s+)?(?:19|20)\d{{2}}|present|current|now"
DATE_RANGE_RE = re.compile(
    rf"({DATE_TOKEN})\s*(?:-|\u2013|\u2014|to)\s*({DATE_TOKEN})", re.IGNORECASE
)
BULLET_RE = re.compile(r"^\s*(?:[\u2022\u00b7\u25cf\u25aa\u2023*-]|\u2013|\u2014)\s*")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z'.-]*(?:\s+[A-Za-z][A-Za-z'.-]*){1,3}$")
ROLE_WORDS = re.compile(
    r"\b(engineer|developer|manager|analyst|designer|intern|lead|consultant|specialist|architect|"
    r"scientist|administrator|assistant|officer|director|coordinator|associate|researcher)\b",
    re.IGNORECASE,
)
DEGREE_RE = re.compile(
    r"\b(bachelor|master|ph\.?\s?d|doctorate|diploma|associate|mba|high school|"
    r"b\.?\s?(?:sc|a|tech|e|eng)\b|m\.?\s?(?:sc|a|tech|e|eng)\b)",
    re.IGNORECASE,
)
INSTITUTION_RE = re.compile(r"\b(university|college|institute|school|academy|polytechnic)\b", re.I)
SOFT_SKILL_TERMS = (
    "communication",
    "teamwork",
    "team player",
    "leadership",
    "problem solving",
    "problem-solving",
    "time management",
    "adaptability",
    "critical thinking",
    "collaboration",
    "creativity",
    "empathy",
    "conflict resolution",
    "attention to detail",
    "work ethic",
    "public speaking",
    "negotiation",
    "mentoring",
    "interpersonal skills",
)
MAX_TEXT = 2000
HEADER_LINE_LIMIT = 12
SKILL_SPLIT_RE = re.compile(r"[,;|\u2022\u00b7\n]")

# Weights for the overall confidence. They sum to 1.0.
CONFIDENCE_WEIGHTS = {
    "name": 0.12,
    "email": 0.10,
    "phone": 0.05,
    "location": 0.03,
    "summary": 0.08,
    "skills": 0.15,
    "experience": 0.20,
    "education": 0.12,
    "projects": 0.05,
    "certifications": 0.04,
    "achievements": 0.02,
    "languages": 0.02,
    "links": 0.02,
}


def _evidence(line: Line | None, snippet: str | None = None) -> list[Evidence]:
    if line is None:
        return []
    return [
        Evidence(
            page=line.page,
            bbox=line.bbox,
            snippet=(snippet if snippet is not None else line.text)[:300],
        )
    ]


def _dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        key = value.casefold()
        if key not in seen:
            seen.add(key)
            result.append(value)
    return result


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", BULLET_RE.sub("", text)).strip(" |,;:-\u2013\u2014")


def _section(sections: list[Section], *kinds: str) -> Section | None:
    for section in sections:
        if section.kind in kinds and section.lines:
            return section
    return None


def _header_lines(sections: list[Section]) -> list[Line]:
    header = next((s for s in sections if s.kind == "header"), None)
    if header is not None:
        return header.lines[:HEADER_LINE_LIMIT]
    return [line for section in sections for line in section.lines][:HEADER_LINE_LIMIT]


# --- contact -------------------------------------------------------------------------------------


def _valid_phone(raw: str) -> bool:
    digits = re.sub(r"\D", "", raw)
    if re.search(r"(?:19|20)\d{2}", raw) and not raw.startswith("+"):
        return False  # date ranges such as 2019 - 2023 look like phone numbers
    if raw.startswith("+"):
        return 7 <= len(digits) <= 15
    return 10 <= len(digits) <= 15


def _find_contact(
    lines: list[Line], sections: list[Section], nlp: Any | None
) -> dict[str, Extracted[str]]:
    result: dict[str, Extracted[str]] = {}
    all_text = "\n".join(line.text for line in lines)

    emails = EMAIL_RE.findall(all_text)
    valid = [e for e in emails if EMAIL_PATTERN.match(e)]
    if valid:
        email = valid[0]
        line = next(line for line in lines if email in line.text)
        result["email"] = Extracted[str](
            value=email, confidence=0.95, evidence=_evidence(line, email)
        )

    phone_line = None
    for line in lines:
        for match in PHONE_RE.finditer(line.text):
            raw = match.group(0).strip()
            if _valid_phone(raw):
                result["phone"] = Extracted[str](
                    value=raw, confidence=0.85, evidence=_evidence(line, raw)
                )
                phone_line = line
                break
        if phone_line is not None:
            break

    header = _header_lines(sections)
    name = _find_name(header, nlp)
    if name is not None:
        result["name"] = name

    location = _find_location(header, nlp)
    if location is not None:
        result["location"] = location

    links = _find_links(lines)
    for key, value in links.items():
        result[key] = value
    return result


def _find_name(header: list[Line], nlp: Any | None) -> Extracted[str] | None:
    candidates = [
        line
        for line in header
        if not AT_TOKEN_RE.search(line.text) and not re.search(r"\d", line.text)
    ]
    if nlp is not None:
        for line in candidates[:6]:
            for ent in nlp(line.text).ents:
                text = ent.text.strip()
                if ent.label_ == "PERSON" and NAME_RE.match(text):
                    return Extracted[str](
                        value=text, confidence=0.85, evidence=_evidence(line, text)
                    )
    # Fallback: a short first line that looks like a name and is not a job title. The model did not
    # confirm it, so confidence is lower. Nothing is reported when no line qualifies.
    if (
        candidates
        and NAME_RE.match(candidates[0].text)
        and not ROLE_WORDS.search(candidates[0].text)
    ):
        line = candidates[0]
        confidence = 0.5 if nlp is not None else 0.4
        return Extracted[str](value=line.text, confidence=confidence, evidence=_evidence(line))
    return None


def _find_location(header: list[Line], nlp: Any | None) -> Extracted[str] | None:
    # Remove emails, phone numbers and URLs first, so only the place text is left to match.
    cleaned: list[tuple[Line, str]] = []
    for line in header:
        text = URL_RE.sub(" ", PHONE_RE.sub(" ", EMAIL_RE.sub(" ", line.text)))
        cleaned.append((line, re.sub(r"\s+", " ", text).strip(" |,")))
    if nlp is not None:
        for line, text in cleaned:
            for ent in nlp(text).ents:
                if ent.label_ == "GPE":
                    # Keep the region after the city when the text shows it: "City, Region".
                    value = ent.text.strip()
                    follow = re.search(rf"{re.escape(value)},\s*([A-Z][A-Za-z.'-]+)", text)
                    if follow:
                        value = follow.group(0)
                    return Extracted[str](
                        value=value, confidence=0.7, evidence=_evidence(line, value)
                    )
    pattern = re.compile(
        r"\b([A-Z][A-Za-z.'-]+(?:\s[A-Z][A-Za-z.'-]+)*,\s*[A-Z][A-Za-z.'-]+(?:\s[A-Z][A-Za-z.'-]+)*)\b"
    )
    for line, text in cleaned:
        match = pattern.search(text)
        if match:
            return Extracted[str](
                value=match.group(1), confidence=0.5, evidence=_evidence(line, match.group(1))
            )
    return None


def _find_links(lines: list[Line]) -> dict[str, Extracted[str]]:
    found: dict[str, Extracted[str]] = {}
    for line in lines:
        text_without_emails = EMAIL_RE.sub(" ", line.text)
        for match in URL_RE.finditer(text_without_emails):
            url = match.group(0).rstrip(".")
            if not re.match(r"^https?://", url, re.IGNORECASE):
                url = "https://" + url
            host = (re.sub(r"^https?://", "", url, flags=re.IGNORECASE).split("/")[0]).lower()
            if host.startswith("www."):
                host = host[4:]
            if host == "github.com" and "github_url" not in found:
                found["github_url"] = Extracted[str](
                    value=url, confidence=0.95, evidence=_evidence(line, match.group(0))
                )
            elif host == "linkedin.com" and "linkedin_url" not in found:
                found["linkedin_url"] = Extracted[str](
                    value=url, confidence=0.95, evidence=_evidence(line, match.group(0))
                )
            elif (
                host not in {"github.com", "linkedin.com"}
                and "portfolio_url" not in found
                and not EMAIL_RE.search(url)
            ):
                found["portfolio_url"] = Extracted[str](
                    value=url, confidence=0.6, evidence=_evidence(line, match.group(0))
                )
    return found


# --- prose and lists -----------------------------------------------------------------------------


def _prose(section: Section | None) -> Extracted[str]:
    if section is None or not section.body:
        return Extracted[str]()
    body = section.body[:MAX_TEXT]
    return Extracted[str](
        value=body, confidence=0.9, evidence=_evidence(section.lines[0], body[:300])
    )


def _strip_table_label(text: str) -> str:
    """A two-cell table row reads "Label | items". Keep only the items when the label is short."""
    if "|" not in text:
        return text
    label, _, rest = text.partition("|")
    if len(label.split()) <= 3 and rest.strip():
        return rest
    return text


def _split_items(section: Section) -> list[tuple[str, Line]]:
    items: list[tuple[str, Line]] = []
    for line in section.lines:
        for part in SKILL_SPLIT_RE.split(_strip_table_label(BULLET_RE.sub("", line.text))):
            cleaned = part.strip(" .")
            if cleaned and len(cleaned) <= 60:
                items.append((cleaned, line))
    return items


def _skills(sections: list[Section]) -> tuple[Extracted[list[str]], Extracted[list[str]]]:
    skills_section = _section(sections, "skills")
    soft_section = _section(sections, "soft_skills")

    technical: list[str] = []
    soft: list[str] = []
    technical_evidence: Line | None = None
    soft_evidence: Line | None = None

    if skills_section is not None:
        for item, line in _split_items(skills_section):
            if item.casefold() in SOFT_SKILL_TERMS:
                continue
            technical.append(item)
            technical_evidence = technical_evidence or line
    if soft_section is not None:
        for item, line in _split_items(soft_section):
            soft.append(item)
            soft_evidence = soft_evidence or line

    soft_confidence = 0.85 if soft else 0.0
    if not soft and skills_section is not None:
        matched = [
            t
            for t in SOFT_SKILL_TERMS
            if re.search(rf"\b{re.escape(t)}\b", skills_section.body, re.I)
        ]
        if matched:
            soft = [term.title() for term in matched]
            soft_evidence = skills_section.lines[0]
            soft_confidence = 0.6

    technical_out = Extracted[list[str]](
        value=_dedupe(technical) or None,
        confidence=0.85 if technical else 0.0,
        evidence=_evidence(technical_evidence),
    )
    soft_out = Extracted[list[str]](
        value=_dedupe(soft) or None,
        confidence=soft_confidence if soft else 0.0,
        evidence=_evidence(soft_evidence),
    )
    return technical_out, soft_out


def _simple_list(section: Section | None, split: bool = False) -> Extracted[list[str]]:
    if section is None:
        return Extracted[list[str]]()
    items: list[str] = []
    evidence_line = section.lines[0] if section.lines else None
    for line in section.lines:
        text = _clean(line.text)
        if not text:
            continue
        parts = SKILL_SPLIT_RE.split(text) if split else [text]
        items.extend(part.strip() for part in parts if part.strip() and len(part.strip()) <= 200)
    values = _dedupe(items)[:60]
    return Extracted[list[str]](
        value=values or None,
        confidence=0.75 if values else 0.0,
        evidence=_evidence(evidence_line),
    )


def _date_parts(text: str) -> tuple[str | None, str | None, str]:
    match = DATE_RANGE_RE.search(text)
    if not match:
        return None, None, text
    start, end = match.group(1).strip(), match.group(2).strip()
    if end.lower() in {"present", "current", "now"}:
        end = "Present"
    rest = (text[: match.start()] + text[match.end() :]).strip(" |,()-\u2013\u2014")
    return start, end, rest


def _split_title_company(text: str) -> tuple[str | None, str | None]:
    parts = [
        p.strip()
        for p in re.split(r"\s+(?:at|@)\s+|\s+[\u2013\u2014|-]\s+|\s*\|\s*|,\s+", text, maxsplit=1)
        if p.strip()
    ]
    if not parts:
        return None, None
    if len(parts) == 1:
        return parts[0], None
    title, company = parts
    if ROLE_WORDS.search(company) and not ROLE_WORDS.search(title):
        title, company = company, title
    return title, company


def _experience(section: Section | None) -> Extracted[list[ExperienceItem]]:
    if section is None:
        return Extracted[list[ExperienceItem]]()
    items: list[ExperienceItem] = []
    current: ExperienceItem | None = None
    first_line: Line | None = None
    for line in section.lines:
        if BULLET_RE.match(line.text):
            if current is None:
                current = ExperienceItem()
                items.append(current)
            current.highlights.append(_clean(line.text))
            continue
        start, end, rest = _date_parts(line.text)
        looks_like_role = bool(
            ROLE_WORDS.search(line.text) or " at " in line.text or "|" in line.text
        )
        if current is None or start is not None or (current.highlights and looks_like_role):
            title, company = _split_title_company(rest)
            current = ExperienceItem(title=title, company=company, start=start, end=end)
            items.append(current)
            first_line = first_line or line
        elif current.company is None and not current.highlights and rest:
            current.company = rest[:200]
        else:
            # Plain text under a role (for example a bullet without a bullet character) is kept.
            current.highlights.append(_clean(line.text))
    if not items:
        return Extracted[list[ExperienceItem]](evidence=_evidence(section.lines[0]))
    confidence = 0.7 if any(i.start for i in items) else 0.5
    return Extracted[list[ExperienceItem]](
        value=items[:30], confidence=confidence, evidence=_evidence(first_line or section.lines[0])
    )


def _education(section: Section | None) -> Extracted[list[EducationItem]]:
    if section is None:
        return Extracted[list[EducationItem]]()
    items: list[EducationItem] = []
    current: EducationItem | None = None
    first_line: Line | None = None
    for line in section.lines:
        if BULLET_RE.match(line.text):
            if current is None:
                current = EducationItem()
                items.append(current)
            current.details.append(_clean(line.text))
            continue
        is_header = bool(
            INSTITUTION_RE.search(line.text)
            or DEGREE_RE.search(line.text)
            or DATE_RANGE_RE.search(line.text)
        )
        if current is None or (
            is_header and (current.institution or current.degree or current.details)
        ):
            current = EducationItem()
            items.append(current)
            first_line = first_line or line
        start, end, rest = _date_parts(line.text)
        current.start = current.start or start
        current.end = current.end or end
        for segment in (s.strip(" ,|") for s in re.split(r",\s+|\s*\|\s*", rest)):
            if not segment:
                continue
            if INSTITUTION_RE.search(segment) and current.institution is None:
                current.institution = segment[:200]
            elif DEGREE_RE.search(segment) and current.degree is None:
                current.degree = segment[:200]
            elif current.institution is None and current.degree is None:
                current.details.append(segment[:200])
    if not items:
        return Extracted[list[EducationItem]](evidence=_evidence(section.lines[0]))
    confidence = 0.7 if any(i.institution for i in items) else 0.5
    return Extracted[list[EducationItem]](
        value=items[:15], confidence=confidence, evidence=_evidence(first_line or section.lines[0])
    )


def _projects(section: Section | None) -> Extracted[list[ProjectItem]]:
    if section is None:
        return Extracted[list[ProjectItem]]()
    items: list[ProjectItem] = []
    current: ProjectItem | None = None
    first_line: Line | None = None
    for line in section.lines:
        if BULLET_RE.match(line.text):
            if current is None:
                current = ProjectItem()
                items.append(current)
            current.highlights.append(_clean(line.text))
            continue
        url_match = URL_RE.search(line.text)
        if current is None or current.highlights or current.description:
            name_part, _, description = line.text.partition(":")
            if not description:
                name_part, description = (
                    re.split(r"\s+[\u2013\u2014-]\s+", line.text, maxsplit=1)[0],
                    "",
                )
            current = ProjectItem(
                name=name_part.strip()[:200] or None,
                description=description.strip()[:1000] or None,
                url=url_match.group(0)[:300] if url_match else None,
            )
            items.append(current)
            first_line = first_line or line
        else:
            current.description = ((current.description or "") + " " + line.text).strip()[:1000]
            if url_match and current.url is None:
                current.url = url_match.group(0)[:300]
    if not items:
        return Extracted[list[ProjectItem]](evidence=_evidence(section.lines[0]))
    return Extracted[list[ProjectItem]](
        value=items[:30], confidence=0.5, evidence=_evidence(first_line or section.lines[0])
    )


def _has_section(sections: list[Section], kind: str) -> bool:
    return any(section.kind == kind and section.lines for section in sections)


def build_parsed(
    document: ExtractedDocument,
    lines: list[Line],
    sections: list[Section],
    nlp: Any | None,
    nlp_label: str | None,
) -> ParsedResume:
    warnings: list[str] = list(document.warnings)
    contact_values = _find_contact(lines, sections, nlp)
    contact = ContactDetails(**contact_values)

    summary_section = _section(sections, "summary")
    objective_section = _section(sections, "objective")
    technical, soft = _skills(sections)
    experience_section = _section(sections, "experience")
    education_section = _section(sections, "education")
    projects_section = _section(sections, "projects")

    parsed = ParsedResume(
        contact=contact,
        professional_summary=_prose(summary_section),
        career_objective=_prose(objective_section),
        technical_skills=technical,
        soft_skills=soft,
        experience=_experience(experience_section),
        education=_education(education_section),
        projects=_projects(projects_section),
        certifications=_simple_list(_section(sections, "certifications")),
        achievements=_simple_list(_section(sections, "achievements")),
        languages=_simple_list(_section(sections, "languages"), split=True),
        sections_detected=[s.kind for s in sections if s.kind not in {"header"} and s.lines],
        warnings=warnings,
        parser=ParserInfo(
            format=document.fmt,
            page_count=document.page_count,
            ocr_used=document.ocr_used,
            nlp_model=nlp_label,
        ),
    )

    if not parsed.sections_detected:
        parsed.warnings.append("no_sections_detected")
    for kind, present in (
        ("experience", parsed.experience.value is not None),
        ("education", parsed.education.value is not None),
        ("skills", parsed.technical_skills.value is not None),
    ):
        if not present:
            parsed.warnings.append(f"missing_section:{kind}")
    if contact.name.value is None:
        parsed.warnings.append("name_not_found")
    if contact.email.value is None:
        parsed.warnings.append("email_not_found")
    if contact.phone.value is None:
        parsed.warnings.append("phone_not_found")
    all_text = "\n".join(line.text for line in lines)
    has_bad_address = any(
        not EMAIL_PATTERN.match(token.strip("()<>,;:")) for token in AT_TOKEN_RE.findall(all_text)
    )
    if has_bad_address and contact.email.value is None:
        parsed.warnings.append("invalid_email_format")
    if nlp is None:
        parsed.warnings.append("nlp_model_unavailable_pattern_rules_used")
    parsed.overall_confidence = _overall_confidence(parsed)
    return parsed


def _overall_confidence(parsed: ParsedResume) -> float:
    contact = parsed.contact
    scores = {
        "name": contact.name.confidence,
        "email": contact.email.confidence,
        "phone": contact.phone.confidence,
        "location": contact.location.confidence,
        "summary": max(parsed.professional_summary.confidence, parsed.career_objective.confidence),
        "skills": parsed.technical_skills.confidence,
        "experience": parsed.experience.confidence,
        "education": parsed.education.confidence,
        "projects": parsed.projects.confidence,
        "certifications": parsed.certifications.confidence,
        "achievements": parsed.achievements.confidence,
        "languages": parsed.languages.confidence,
        "links": max(
            contact.github_url.confidence,
            contact.linkedin_url.confidence,
            contact.portfolio_url.confidence,
        ),
    }
    total = sum(CONFIDENCE_WEIGHTS[k] * scores[k] for k in CONFIDENCE_WEIGHTS)
    if parsed.parser.ocr_used:
        total *= 0.8
    return round(min(max(total, 0.0), 1.0), 3)
