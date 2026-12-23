"""Cover letter generator (Phase 19): tones, verified achievements, company details, regeneration,
PDF and DOCX export, usage, and the ownership and audit rules.

Nothing here calls a model. Every sentence must come from the resume, the job or the company text
the user typed.
"""

from __future__ import annotations

import io
from typing import Any

import pytest
from docx import Document
from rest_framework.test import APIClient

from apps.accounts.models import AuditLog
from apps.cover_letters.drafting import VARIANTS, build_draft, unsupported_figures
from apps.cover_letters.export import file_name
from apps.cover_letters.models import CoverLetter
from apps.jobs.models import JobDescription
from apps.resumes.models import Resume, ResumeVersion
from apps.subscriptions.models import UsageRecord

pytestmark = pytest.mark.django_db
API = "/api/v1"
JOB_TEXT = """Backend engineer
Requirements
- Strong Python and Django skills
- Working PostgreSQL knowledge
"""
RESUME = """Jane Example
Experience
- Built the billing API used by 40 teams
- Helped the team with reporting
- Cut build time by 50% in 2024
Skills
Python, Django, PostgreSQL
"""
ALL_TONES = ["professional", "formal", "concise", "enthusiastic", "fresher", "experienced"]


@pytest.fixture
def job(user_a: Any) -> JobDescription:
    return JobDescription.objects.create(
        owner=user_a, title="Backend engineer", company="Example Co", raw_text=JOB_TEXT
    )


@pytest.fixture
def version(resume_a: Resume, user_a: Any) -> ResumeVersion:
    return ResumeVersion.objects.create(
        resume=resume_a, version_number=1, content_text=RESUME, created_by=user_a
    )


@pytest.fixture
def letter(user_a: Any, job: JobDescription, version: ResumeVersion) -> CoverLetter:
    return CoverLetter.objects.create(
        owner=user_a, title="Example Co letter", job=job, resume_version=version
    )


def _draft(tone: str = "professional", **overrides: Any) -> Any:
    options: dict[str, Any] = {
        "tone": tone,
        "resume_text": RESUME,
        "job_title": "Backend engineer",
        "company": "Example Co",
        "job_raw_text": JOB_TEXT,
    }
    options.update(overrides)
    return build_draft(**options)


# tones and grounding -----------------------------------------------------------------------


def test_the_model_offers_the_six_requested_tones() -> None:
    assert [value for value, _ in CoverLetter.Tone.choices] == ALL_TONES


def test_an_unknown_tone_is_refused() -> None:
    from apps.cover_letters.errors import CoverLetterError

    with pytest.raises(CoverLetterError):
        _draft("sarcastic")


@pytest.mark.parametrize("tone", ALL_TONES)
def test_every_tone_opens_differently_and_says_the_role(tone: str) -> None:
    first_line = _draft(tone).body.splitlines()[0]
    assert "Backend engineer" in first_line


def test_the_opening_differs_between_tones() -> None:
    openings = {_draft(tone).body.splitlines()[0] for tone in ALL_TONES}
    assert len(openings) == len(ALL_TONES)


@pytest.mark.parametrize(
    "tone", ["professional", "formal", "enthusiastic", "fresher", "experienced"]
)
def test_the_grounded_middle_is_the_same_for_these_tones(tone: str) -> None:
    reference = _draft("professional").body.split("\n\n")
    other = _draft(tone).body.split("\n\n")
    assert reference[1:-2] == other[1:-2]


def test_concise_keeps_one_example_and_is_shorter() -> None:
    concise = _draft("concise").body
    formal = _draft("formal").body
    assert len(concise.split()) < len(formal.split())
    assert concise.count("\n\n") < formal.count("\n\n")
    assert "One example from my work" not in concise
    assert "Another example" not in concise


def test_a_fresher_letter_never_claims_a_degree_or_years() -> None:
    body = _draft("fresher").body.lower()
    assert "graduat" not in body
    assert "years" not in body


def test_experienced_states_years_only_when_the_resume_states_them() -> None:
    with_years = _draft(
        "experienced", resume_text=RESUME + "\nTotal of 6 years of experience in software.\n"
    )
    assert "I have 6 years of experience." in with_years.body
    without = _draft("experienced")
    assert "years" not in without.body
    assert any("no years of experience" in note for note in without.notes)


def test_every_figure_in_every_tone_comes_from_the_sources() -> None:
    for tone in ALL_TONES:
        draft = _draft(tone)
        assert unsupported_figures(draft.body, [RESUME, JOB_TEXT]) == [], tone


# verified achievements ---------------------------------------------------------------------


def test_only_achievements_with_a_metric_or_outcome_are_called_verified() -> None:
    draft = _draft()
    assert "Built the billing API used by 40 teams." in draft.body
    assert "Cut build time by 50% in 2024." in draft.body
    assert "Helped the team with reporting" not in draft.body
    assert draft.achievements == [
        "Built the billing API used by 40 teams",
        "Cut build time by 50% in 2024",
    ]


def test_without_a_measurable_result_the_letter_says_so_and_claims_none() -> None:
    plain = "Jane\n- Helped the team with reporting\n- Wrote the onboarding notes\n"
    draft = _draft(resume_text=plain)
    assert any("no resume bullet has a measurable result" in n.lower() for n in draft.notes)
    assert "%" not in draft.body


# company details ---------------------------------------------------------------------------


def test_company_details_appear_only_as_the_users_own_sentences() -> None:
    info = "The team builds payment tools for small shops. They have offices in two cities."
    draft = _draft("professional", company_info=info)
    assert "The team builds payment tools for small shops." in draft.body
    assert "About Example Co" in draft.body
    assert "Series B" not in draft.body  # never supplied, never written


def test_no_company_is_invented_when_the_job_has_none() -> None:
    draft = _draft(company="", job_raw_text=JOB_TEXT)
    assert " at " not in draft.body.splitlines()[0]
    assert "your team" in draft.body


def test_a_number_in_the_company_text_is_allowed_and_no_other_number_is_added() -> None:
    info = "The company serves 500 shops."
    draft = _draft(company_info=info)
    assert unsupported_figures(draft.body, [RESUME, JOB_TEXT, info]) == []


# regeneration ------------------------------------------------------------------------------


def test_regenerating_changes_the_wording_and_keeps_the_facts(
    client_a: APIClient, letter: CoverLetter
) -> None:
    first = client_a.post(f"{API}/cover-letters/{letter.pk}/draft/", {}, format="json")
    second = client_a.post(f"{API}/cover-letters/{letter.pk}/draft/", {}, format="json")
    a = first.json()["data"]
    b = second.json()["data"]
    assert (a["variant"], b["variant"]) == (0, 1)
    assert a["body"] != b["body"]
    assert a["achievements"] == b["achievements"]
    assert a["claims"] == b["claims"]


def test_the_variant_wraps_after_the_last_wording(letter: CoverLetter, user_a: Any) -> None:
    from apps.cover_letters.drafting import draft_letter

    variants = [draft_letter(letter, actor=user_a).variant for _ in range(VARIANTS + 1)]
    assert variants == [0, 1, 2, 0]


def test_a_chosen_tone_is_saved_with_the_letter(client_a: APIClient, letter: CoverLetter) -> None:
    response = client_a.post(
        f"{API}/cover-letters/{letter.pk}/draft/", {"tone": "fresher"}, format="json"
    )
    assert response.status_code == 200
    letter.refresh_from_db()
    assert letter.tone == "fresher"


def test_an_out_of_range_variant_is_refused(client_a: APIClient, letter: CoverLetter) -> None:
    response = client_a.post(
        f"{API}/cover-letters/{letter.pk}/draft/", {"variant": 7}, format="json"
    )
    assert response.status_code == 400


def test_company_details_longer_than_the_limit_are_refused(
    client_a: APIClient, letter: CoverLetter
) -> None:
    response = client_a.post(
        f"{API}/cover-letters/{letter.pk}/draft/", {"company_info": "x" * 2001}, format="json"
    )
    assert response.status_code == 400


def test_each_draft_records_usage(client_a: APIClient, letter: CoverLetter, user_a: Any) -> None:
    client_a.post(f"{API}/cover-letters/{letter.pk}/draft/", {}, format="json")
    client_a.post(f"{API}/cover-letters/{letter.pk}/draft/", {}, format="json")
    total = sum(
        row.count
        for row in UsageRecord.objects.filter(
            owner=user_a, feature=UsageRecord.Feature.COVER_LETTER
        )
    )
    assert total == 2


def test_the_cover_letter_scope_has_its_own_rate_limit() -> None:
    from django.conf import settings as django_settings

    assert django_settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["cover_letter"] == "60/hour"


# export ------------------------------------------------------------------------------------


def test_a_pdf_export_is_a_pdf_file_named_after_the_letter(
    client_a: APIClient, letter: CoverLetter
) -> None:
    client_a.post(f"{API}/cover-letters/{letter.pk}/draft/", {}, format="json")
    response = client_a.get(f"{API}/cover-letters/{letter.pk}/export/", {"output": "pdf"})
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")
    assert response["Content-Disposition"] == 'attachment; filename="example-co-letter.pdf"'


def test_a_docx_export_contains_the_letter_text_as_written(
    client_a: APIClient, letter: CoverLetter
) -> None:
    client_a.post(f"{API}/cover-letters/{letter.pk}/draft/", {}, format="json")
    letter.refresh_from_db()
    response = client_a.get(f"{API}/cover-letters/{letter.pk}/export/", {"output": "docx"})
    assert response.status_code == 200
    assert response.content.startswith(b"PK")
    document = Document(io.BytesIO(response.content))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "Built the billing API used by 40 teams." in text
    assert text.strip().endswith("[Your name]")


def test_pdf_export_escapes_markup_in_the_letter(client_a: APIClient, letter: CoverLetter) -> None:
    letter.body = "<b>Bold</b> & <script>alert(1)</script>\n\nSecond paragraph."
    letter.save(update_fields=["body"])
    response = client_a.get(f"{API}/cover-letters/{letter.pk}/export/", {"output": "pdf"})
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")


def test_an_export_of_an_empty_letter_is_refused(client_a: APIClient, letter: CoverLetter) -> None:
    response = client_a.get(f"{API}/cover-letters/{letter.pk}/export/", {"output": "pdf"})
    assert response.status_code == 400


@pytest.mark.parametrize("fmt", ["exe", "html", ""])
def test_only_pdf_and_docx_are_offered(client_a: APIClient, letter: CoverLetter, fmt: str) -> None:
    letter.body = "Some text."
    letter.save(update_fields=["body"])
    response = client_a.get(f"{API}/cover-letters/{letter.pk}/export/", {"output": fmt})
    assert response.status_code == 400


def test_the_default_format_is_pdf(client_a: APIClient, letter: CoverLetter) -> None:
    letter.body = "Some text."
    letter.save(update_fields=["body"])
    response = client_a.get(f"{API}/cover-letters/{letter.pk}/export/")
    assert response["Content-Type"] == "application/pdf"


def test_another_user_cannot_export_the_letter(client_b: APIClient, letter: CoverLetter) -> None:
    letter.body = "Some text."
    letter.save(update_fields=["body"])
    assert client_b.get(f"{API}/cover-letters/{letter.pk}/export/").status_code == 404


def test_an_export_is_logged_without_the_letter_text(
    client_a: APIClient, letter: CoverLetter
) -> None:
    letter.body = "Secret sentence that must not be logged."
    letter.save(update_fields=["body"])
    client_a.get(f"{API}/cover-letters/{letter.pk}/export/", {"output": "docx"})
    entries = AuditLog.objects.filter(action="cover_letter.exported")
    assert entries.count() == 1
    assert entries.first().metadata == {"format": "docx"}
    assert "Secret sentence" not in repr(entries.first().metadata)


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Example Co letter", "example-co-letter"),
        ('../../etc/passwd"\r\n', "etc-passwd"),
        ("   ", "cover-letter"),
        ("ü!!", "cover-letter"),
    ],
)
def test_file_names_are_safe(title: str, expected: str) -> None:
    name = file_name(title, "pdf")
    assert name == f"{expected}.pdf"
    assert '"' not in name and "/" not in name and "\r" not in name
