"""Text-only resume editor (Phase 12 builder): edit a version's text and save it as a new version.

No visual templates (FR-503). The original version stays; the edit is appended as manual_edit.
"""

from __future__ import annotations

from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.resumes.models import Resume, ResumeVersion

pytestmark = pytest.mark.django_db
API = "/api/v1"


def test_latest_version_text_is_listed_for_the_editor(
    client_a: APIClient, resume_a: Resume, version_a: ResumeVersion
) -> None:
    rows = client_a.get(f"{API}/resume-versions/", {"resume": str(resume_a.pk)}).json()["data"]
    assert rows[0]["id"] == str(version_a.pk)
    assert rows[0]["content_text"] == version_a.content_text


def test_saving_an_edit_appends_a_manual_version(
    client_a: APIClient, resume_a: Resume, version_a: ResumeVersion
) -> None:
    response = client_a.post(
        f"{API}/resume-versions/",
        {
            "resume": str(resume_a.pk),
            "source": "manual_edit",
            "content_text": "Experience\n- Built the reporting API for three teams\n",
        },
        format="json",
    )
    assert response.status_code == 201, response.content
    created = response.json()["data"]
    assert created["version_number"] == 2
    assert created["source"] == "manual_edit"
    # The original version is untouched.
    version_a.refresh_from_db()
    assert version_a.content_text == "Alice's private resume text."


def test_an_edit_cannot_be_saved_to_another_users_resume(
    client_b: APIClient, resume_a: Resume
) -> None:
    response = client_b.post(
        f"{API}/resume-versions/",
        {"resume": str(resume_a.pk), "source": "manual_edit", "content_text": "Intruder text"},
        format="json",
    )
    assert response.status_code == 400
    assert not ResumeVersion.objects.filter(content_text="Intruder text").exists()


def test_a_blank_edit_is_refused(client_a: APIClient, resume_a: Resume, version_a: Any) -> None:
    response = client_a.post(
        f"{API}/resume-versions/",
        {"resume": str(resume_a.pk), "source": "manual_edit", "content_text": "   "},
        format="json",
    )
    assert response.status_code == 400
