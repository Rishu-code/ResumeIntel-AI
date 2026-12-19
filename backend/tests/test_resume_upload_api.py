"""Upload-to-parsed-result workflow through the API, with Celery running eagerly.

The parser runs in the task after the transaction commits. Tests use
django_capture_on_commit_callbacks
so that the commit hooks run inside the test transaction.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest import mock

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.resumes.models import Resume, ResumeFile, ResumeParseJob, ResumeVersion
from apps.resumes.tasks import parse_resume_job

FIXTURES = Path(__file__).parent / "fixtures" / "resumes"
UPLOAD = "/api/v1/resumes/upload/"
PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@pytest.fixture
def upload_root(tmp_path: Path, settings: Any) -> Path:
    root = tmp_path / "uploads"
    settings.RESUME_UPLOAD_ROOT = str(root)
    return root


def fixture_bytes(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def upload(
    client: Any, name: str, data: bytes, content_type: str, capture: Any, title: str | None = None
) -> Any:
    payload: dict[str, Any] = {"file": SimpleUploadedFile(name, data, content_type=content_type)}
    if title is not None:
        payload["title"] = title
    with capture(execute=True):
        return client.post(UPLOAD, payload, format="multipart")


def job_of(client: Any, job_id: str) -> dict[str, Any]:
    response = client.get(f"/api/v1/resume-parse-jobs/{job_id}/")
    assert response.status_code == 200, response.content
    return response.json()["data"]


def upload_and_parse(client: Any, name: str, content_type: str, capture: Any) -> dict[str, Any]:
    response = upload(client, name, fixture_bytes(name), content_type, capture)
    assert response.status_code == 202, response.content
    return response.json()["data"]


# --- happy path --------------------------------------------------------------------------------


def test_pdf_upload_runs_to_a_parsed_preview(
    client_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    data = upload_and_parse(
        client_a, "synthetic_single_column.pdf", PDF, django_capture_on_commit_callbacks
    )
    resume_id = data["resume"]["id"]
    job = job_of(client_a, data["job"]["id"])
    assert job["status"] == "succeeded"
    assert job["progress"] == 100
    assert job["version"] is not None

    preview = client_a.get(f"/api/v1/resumes/{resume_id}/preview/")
    assert preview.status_code == 200
    body = preview.json()["data"]
    assert body["parsed"]["contact"]["email"]["value"] == "sample.candidate@example.test"
    assert body["parsed"]["contact"]["name"]["evidence"][0]["page"] == 1
    assert body["pages"][0]["blocks"], "page text with positions is returned for preview"
    assert body["version_number"] == 1


def test_resume_detail_reports_source_file_and_latest_job(
    client_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    data = upload_and_parse(
        client_a, "synthetic_resume.docx", DOCX, django_capture_on_commit_callbacks
    )
    detail = client_a.get(f"/api/v1/resumes/{data['resume']['id']}/").json()["data"]
    assert detail["source_file"]["original_name"] == "synthetic_resume.docx"
    assert detail["source_file"]["available"] is True
    assert detail["latest_parse_job"]["status"] == "succeeded"


def test_version_history_lists_parsed_version_with_confidence(
    client_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    data = upload_and_parse(
        client_a, "synthetic_resume.txt", "text/plain", django_capture_on_commit_callbacks
    )
    versions = client_a.get(f"/api/v1/resumes/{data['resume']['id']}/versions/").json()
    rows = versions["data"]
    assert len(rows) == 1
    assert rows[0]["source"] == "upload_parsed"
    assert rows[0]["parse_confidence"] is not None
    assert "meta" in versions


def test_stored_file_has_a_server_generated_name_under_the_private_root(
    client_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    data = upload_and_parse(
        client_a, "synthetic_resume.txt", "text/plain", django_capture_on_commit_callbacks
    )
    source = ResumeFile.objects.get(resume_id=data["resume"]["id"])
    assert "synthetic" not in source.file.name
    assert source.file.name.endswith(".txt")
    stored = upload_root / source.file.name
    assert stored.is_file()
    assert stored.resolve().is_relative_to(upload_root.resolve())


def test_duplicate_titles_get_a_numbered_suffix(
    client_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    first = upload(
        client_a,
        "synthetic_resume.txt",
        fixture_bytes("synthetic_resume.txt"),
        "text/plain",
        django_capture_on_commit_callbacks,
    )
    second = upload(
        client_a,
        "synthetic_resume.txt",
        fixture_bytes("synthetic_resume.txt"),
        "text/plain",
        django_capture_on_commit_callbacks,
    )
    assert first.json()["data"]["resume"]["title"] == "synthetic_resume"
    assert second.json()["data"]["resume"]["title"] == "synthetic_resume (2)"


def test_upload_requires_authentication(upload_root: Path) -> None:
    from rest_framework.test import APIClient

    response = APIClient().post(
        UPLOAD,
        {"file": SimpleUploadedFile("cv.txt", b"hello", content_type="text/plain")},
        format="multipart",
    )
    assert response.status_code == 403


# --- rejected uploads --------------------------------------------------------------------------


def test_unsupported_type_is_rejected_and_nothing_is_stored(
    client_a: Any, user_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    response = upload(
        client_a, "photo.png", b"\x89PNG\r\n\x1a\n", "image/png", django_capture_on_commit_callbacks
    )
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "unsupported_format"
    assert not Resume.objects.filter(owner=user_a).exists()


def test_oversized_upload_is_rejected(
    client_a: Any, upload_root: Path, settings: Any, django_capture_on_commit_callbacks: Any
) -> None:
    settings.RESUME_MAX_UPLOAD_BYTES = 1024
    response = upload(
        client_a, "big.txt", b"a" * 4096, "text/plain", django_capture_on_commit_callbacks
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "file_too_large"


def test_extension_must_match_the_file_signature(
    client_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    response = upload(
        client_a, "cv.pdf", b"<html>not a pdf</html>", PDF, django_capture_on_commit_callbacks
    )
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "unsupported_format"


# --- parse failures are recorded on the job -----------------------------------------------------


@pytest.mark.parametrize(
    ("name", "content_type", "code"),
    [
        ("synthetic_encrypted.pdf", PDF, "password_protected"),
        ("synthetic_scanned.pdf", PDF, "scanned_document"),
        ("synthetic_corrupted.docx", DOCX, "corrupted_document"),
        ("synthetic_whitespace.txt", "text/plain", "empty_document"),
    ],
)
def test_failed_parses_record_a_code_and_no_result(
    client_a: Any,
    upload_root: Path,
    django_capture_on_commit_callbacks: Any,
    name: str,
    content_type: str,
    code: str,
) -> None:
    data = upload_and_parse(client_a, name, content_type, django_capture_on_commit_callbacks)
    job = job_of(client_a, data["job"]["id"])
    assert job["status"] == "failed"
    assert job["error_code"] == code
    assert job["error_message"]
    assert job["version"] is None
    preview = client_a.get(f"/api/v1/resumes/{data['resume']['id']}/preview/")
    assert preview.status_code == 409
    assert preview.json()["error"]["code"] == "not_parsed"
    assert "has not been parsed" in preview.json()["error"]["message"]


def test_queue_outage_marks_the_job_failed_instead_of_hanging(
    client_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    with mock.patch(
        "apps.resumes.tasks.parse_resume_job.delay", side_effect=ConnectionError("broker down")
    ):
        response = upload(
            client_a,
            "synthetic_resume.txt",
            fixture_bytes("synthetic_resume.txt"),
            "text/plain",
            django_capture_on_commit_callbacks,
        )
    assert response.status_code == 202
    job = job_of(client_a, response.json()["data"]["job"]["id"])
    assert job["status"] == "failed"
    assert job["error_code"] == "queue_unavailable"


# --- re-parse, deletion and isolation ----------------------------------------------------------


def test_reparse_adds_a_new_version(
    client_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    data = upload_and_parse(
        client_a, "synthetic_resume.txt", "text/plain", django_capture_on_commit_callbacks
    )
    resume_id = data["resume"]["id"]
    with django_capture_on_commit_callbacks(execute=True):
        response = client_a.post(f"/api/v1/resumes/{resume_id}/parse/")
    assert response.status_code == 202
    versions = list(ResumeVersion.objects.filter(resume_id=resume_id).order_by("version_number"))
    assert [v.version_number for v in versions] == [1, 2]
    assert versions[1].source == "upload_parsed"


def test_parse_is_refused_while_a_job_is_active(
    client_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    data = upload_and_parse(
        client_a, "synthetic_resume.txt", "text/plain", django_capture_on_commit_callbacks
    )
    ResumeParseJob.objects.create(
        owner=ResumeFile.objects.get(resume_id=data["resume"]["id"]).owner,
        resume_id=data["resume"]["id"],
        status=ResumeParseJob.Status.QUEUED,
    )
    response = client_a.post(f"/api/v1/resumes/{data['resume']['id']}/parse/")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "parse_in_progress"


def test_tampered_stored_file_is_not_parsed(
    client_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    data = upload_and_parse(
        client_a, "synthetic_resume.txt", "text/plain", django_capture_on_commit_callbacks
    )
    source = ResumeFile.objects.get(resume_id=data["resume"]["id"])
    (upload_root / source.file.name).write_bytes(
        b"Someone else's resume, Jane Doe, jane@example.test"
    )
    with django_capture_on_commit_callbacks(execute=True):
        response = client_a.post(f"/api/v1/resumes/{data['resume']['id']}/parse/")
    job = job_of(client_a, response.json()["data"]["id"])
    assert job["status"] == "failed"
    assert "integrity" in job["error_message"]


def test_delete_removes_the_original_file_and_hides_the_resume(
    client_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    data = upload_and_parse(
        client_a, "synthetic_resume.docx", DOCX, django_capture_on_commit_callbacks
    )
    resume_id = data["resume"]["id"]
    source = ResumeFile.objects.get(resume_id=resume_id)
    stored = upload_root / source.file.name
    assert stored.exists()

    response = client_a.delete(f"/api/v1/resumes/{resume_id}/")
    assert response.status_code == 204
    assert not stored.exists(), "the original upload is removed at once"
    assert client_a.get(f"/api/v1/resumes/{resume_id}/").status_code == 404
    assert client_a.get(f"/api/v1/resumes/{resume_id}/preview/").status_code == 404
    assert client_a.get(f"/api/v1/resume-parse-jobs/{data['job']['id']}/").status_code == 404
    with django_capture_on_commit_callbacks(execute=True):
        assert client_a.post(f"/api/v1/resumes/{resume_id}/parse/").status_code == 404


def test_another_user_cannot_see_or_change_a_resume(
    client_a: Any, client_b: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    data = upload_and_parse(
        client_a, "synthetic_resume.txt", "text/plain", django_capture_on_commit_callbacks
    )
    resume_id = data["resume"]["id"]
    job_id = data["job"]["id"]
    assert client_b.get(f"/api/v1/resumes/{resume_id}/").status_code == 404
    assert client_b.get(f"/api/v1/resumes/{resume_id}/preview/").status_code == 404
    assert client_b.get(f"/api/v1/resumes/{resume_id}/versions/").status_code == 404
    assert client_b.get(f"/api/v1/resume-parse-jobs/{job_id}/").status_code == 404
    with django_capture_on_commit_callbacks(execute=True):
        assert client_b.post(f"/api/v1/resumes/{resume_id}/parse/").status_code == 404
    assert client_b.delete(f"/api/v1/resumes/{resume_id}/").status_code == 404
    assert client_b.get("/api/v1/resumes/").json()["data"] == []
    assert Resume.objects.filter(pk=resume_id).exists()


def test_parse_task_does_nothing_when_run_twice(
    client_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    data = upload_and_parse(
        client_a, "synthetic_resume.txt", "text/plain", django_capture_on_commit_callbacks
    )
    assert parse_resume_job(data["job"]["id"]) == "skipped"
    assert ResumeVersion.objects.filter(resume_id=data["resume"]["id"]).count() == 1


def test_deleting_an_account_removes_the_stored_resume_files(
    client_a: Any, user_a: Any, upload_root: Path, django_capture_on_commit_callbacks: Any
) -> None:
    data = upload_and_parse(
        client_a, "synthetic_resume.txt", "text/plain", django_capture_on_commit_callbacks
    )
    stored = upload_root / ResumeFile.objects.get(resume_id=data["resume"]["id"]).file.name
    assert stored.is_file()

    user_a.delete()

    assert not stored.exists(), "account deletion must not leave the original upload on disk"
    assert not ResumeFile.objects.filter(resume_id=data["resume"]["id"]).exists()
