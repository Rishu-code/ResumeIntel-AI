"""Admin never shows private user content (PrivateContentAdmin).

The changelist and change pages show metadata only, and no admin class lists a private
field in list_display or search_fields.
"""

from __future__ import annotations

from typing import Any

import pytest
from django.apps import apps
from django.contrib import admin
from django.test import Client

from apps.resumes.models import Resume, ResumeVersion
from core.admin_base import PrivateContentAdmin

pytestmark = pytest.mark.django_db
MARKER = "PRIVATE-MARKER-7f3a resume sentence"


@pytest.fixture
def staff_client(make_user: Any) -> Client:
    user = make_user("admin-view@example.test")
    user.is_staff = True
    user.is_superuser = True
    user.save(update_fields=["is_staff", "is_superuser"])
    client = Client()
    client.force_login(user)
    return client


def test_every_private_content_admin_hides_its_private_fields() -> None:
    for model_admin in admin.site._registry.values():
        if not isinstance(model_admin, PrivateContentAdmin):
            continue
        for field in model_admin.private_fields:
            assert field not in model_admin.list_display, (model_admin, field)
            assert field not in model_admin.search_fields, (model_admin, field)
            assert field not in (model_admin.list_filter or ()), (model_admin, field)


def test_private_admins_forbid_add_change_and_delete(staff_client: Client) -> None:
    for model_admin in admin.site._registry.values():
        if isinstance(model_admin, PrivateContentAdmin):
            request = type("R", (), {"user": None})()
            assert model_admin.has_add_permission(request) is False
            assert model_admin.has_change_permission(request) is False
            assert model_admin.has_delete_permission(request) is False


def test_version_changelist_does_not_show_the_resume_text(
    staff_client: Client, resume_a: Resume, user_a: Any
) -> None:
    ResumeVersion.objects.create(
        resume=resume_a,
        version_number=1,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=f"Experience\n- {MARKER}\n",
        created_by=user_a,
    )
    response = staff_client.get("/admin/resumes/resumeversion/")
    assert response.status_code == 200
    assert MARKER not in response.content.decode()
    # Metadata is still listed.
    assert resume_a.title.encode() in response.content


def test_version_change_page_does_not_show_the_resume_text(
    staff_client: Client, resume_a: Resume, user_a: Any
) -> None:
    version = ResumeVersion.objects.create(
        resume=resume_a,
        version_number=1,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=f"Experience\n- {MARKER}\n",
        created_by=user_a,
    )
    response = staff_client.get(f"/admin/resumes/resumeversion/{version.pk}/change/")
    assert response.status_code in (200, 403)
    assert MARKER not in response.content.decode()


def test_private_admin_classes_are_registered_for_real_models() -> None:
    # Guard against a private admin being registered for a model that does not exist.
    registered = {m for m in admin.site._registry}
    assert ResumeVersion in registered
    assert Resume in registered
    assert all(model in apps.get_models() for model in registered)
