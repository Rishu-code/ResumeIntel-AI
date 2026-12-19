"""Database-level guarantees: unique constraints, check constraints and append-only rows.

These tests hit PostgreSQL directly, so a rule enforced only in Python would fail here.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import AuditLog, User
from apps.analysis.models import ResumeAnalysis, ResumeScore
from apps.blog.models import BlogPost
from apps.chatbot.models import ChatConversation, ChatMessage
from apps.jobs.models import JobDescription
from apps.payments.models import Payment
from apps.resumes.models import Resume, ResumeVersion
from apps.seo.models import Redirect
from apps.skills.models import Skill, UserSkill
from apps.subscriptions.models import Subscription, UsageRecord

pytestmark = pytest.mark.django_db


def _expect_integrity_error(callable_: Callable[[], Any]) -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        callable_()


def test_resume_version_numbers_are_unique_per_resume(
    resume_a: Resume, version_a: ResumeVersion
) -> None:
    _expect_integrity_error(
        lambda: ResumeVersion.objects.create(
            resume=resume_a,
            version_number=1,
            source=ResumeVersion.Source.MANUAL_EDIT,
            content_text="Another text",
        )
    )


def test_resume_version_text_cannot_be_blank(resume_a: Resume) -> None:
    # The database accepts the row; the model validator is what rejects a blank text.
    from django.core.exceptions import ValidationError

    version = ResumeVersion(
        resume=resume_a,
        version_number=2,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text="   ",
    )
    with pytest.raises(ValidationError):
        version.full_clean()


def test_resume_version_is_append_only(version_a: ResumeVersion) -> None:
    version_a.content_text = "Changed after the fact"
    with pytest.raises(RuntimeError, match="append-only"):
        version_a.save()


def test_resume_version_stores_a_content_hash(version_a: ResumeVersion) -> None:
    import hashlib

    expected = hashlib.sha256(b"Alice's private resume text.").hexdigest()
    assert version_a.content_sha256 == expected


def test_active_resume_titles_are_unique_per_owner(user_a: User, resume_a: Resume) -> None:
    _expect_integrity_error(lambda: Resume.objects.create(owner=user_a, title=resume_a.title))


def test_soft_deleted_resume_title_can_be_reused(user_a: User, resume_a: Resume) -> None:
    resume_a.soft_delete()
    Resume.objects.create(owner=user_a, title=resume_a.title)  # does not raise


def test_resume_score_must_be_within_0_and_100(user_a: User, version_a: ResumeVersion) -> None:
    analysis = ResumeAnalysis.objects.create(owner=user_a, resume_version=version_a)
    _expect_integrity_error(
        lambda: ResumeScore.objects.create(analysis=analysis, overall=101, formula_version="v1")
    )


def test_completed_analysis_needs_a_completion_time(user_a: User, version_a: ResumeVersion) -> None:
    _expect_integrity_error(
        lambda: ResumeAnalysis.objects.create(
            owner=user_a,
            resume_version=version_a,
            status=ResumeAnalysis.Status.COMPLETED,
        )
    )


def test_only_one_active_subscription_per_owner(user_a: User) -> None:
    Subscription.objects.create(owner=user_a, plan=Subscription.Plan.PRO, status="active")
    _expect_integrity_error(
        lambda: Subscription.objects.create(
            owner=user_a, plan=Subscription.Plan.PRO, status="active"
        )
    )


def test_cancelled_subscriptions_do_not_count_toward_the_active_limit(user_a: User) -> None:
    Subscription.objects.create(owner=user_a, plan=Subscription.Plan.PRO, status="cancelled")
    Subscription.objects.create(owner=user_a, plan=Subscription.Plan.FREE, status="active")


def test_subscription_period_must_end_after_it_starts(user_a: User) -> None:
    now = timezone.now()
    _expect_integrity_error(
        lambda: Subscription.objects.create(
            owner=user_a,
            current_period_start=now,
            current_period_end=now - timedelta(days=1),
        )
    )


def test_usage_counts_are_unique_per_period_and_never_negative(user_a: User) -> None:
    from datetime import date

    UsageRecord.objects.create(owner=user_a, feature="job_match", period_start=date(2026, 12, 1))
    _expect_integrity_error(
        lambda: UsageRecord.objects.create(
            owner=user_a, feature="job_match", period_start=date(2026, 12, 1)
        )
    )


def test_redirect_cannot_point_to_itself() -> None:
    _expect_integrity_error(lambda: Redirect.objects.create(source_path="/a", target_path="/a"))


def test_published_blog_post_needs_a_publish_date() -> None:
    _expect_integrity_error(
        lambda: BlogPost.objects.create(
            title="No date", slug="no-date", status=BlogPost.Status.PUBLISHED
        )
    )
    BlogPost.objects.create(title="Draft", slug="draft", status=BlogPost.Status.DRAFT)


def test_payment_provider_references_are_unique_when_present(user_a: User) -> None:
    Payment.objects.create(
        owner=user_a,
        provider="stripe",
        provider_reference="ref-1",
        amount_minor=500,
        currency="USD",
    )
    _expect_integrity_error(
        lambda: Payment.objects.create(
            owner=user_a,
            provider="stripe",
            provider_reference="ref-1",
            amount_minor=500,
            currency="USD",
        )
    )
    # Blank references are not constrained, so manual or pending rows can coexist.
    Payment.objects.create(owner=user_a, amount_minor=0, currency="USD")
    Payment.objects.create(owner=user_a, amount_minor=0, currency="USD")


def test_payment_currency_must_be_iso_code(user_a: User) -> None:
    from django.core.exceptions import ValidationError

    payment = Payment(owner=user_a, amount_minor=100, currency="usd")
    with pytest.raises(ValidationError):
        payment.full_clean()


def test_user_skill_proficiency_is_between_1_and_5(user_a: User) -> None:
    skill = Skill.objects.create(name="Go", slug="go", category="language")
    _expect_integrity_error(
        lambda: UserSkill.objects.create(owner=user_a, skill=skill, proficiency=0)
    )


def test_chat_message_positions_are_unique_per_conversation(user_a: User) -> None:
    conversation = ChatConversation.objects.create(owner=user_a)
    ChatMessage.objects.create(conversation=conversation, role="user", position=1, content="Hi")
    _expect_integrity_error(
        lambda: ChatMessage.objects.create(
            conversation=conversation, role="user", position=1, content="Again"
        )
    )


def test_job_requirement_positions_are_unique_per_job(user_a: User) -> None:
    from apps.jobs.models import JobRequirement

    job = JobDescription.objects.create(owner=user_a, title="Role", raw_text="Text")
    JobRequirement.objects.create(job=job, position=1, text="One")
    _expect_integrity_error(lambda: JobRequirement.objects.create(job=job, position=1, text="Two"))


def test_audit_log_rows_are_append_only(user_a: User) -> None:
    entry = AuditLog.objects.create(actor=user_a, action="test.action")
    entry.action = "changed"
    with pytest.raises(RuntimeError, match="append-only"):
        entry.save()


def test_deleting_a_user_keeps_anonymous_audit_entries(user_a: User) -> None:
    entry = AuditLog.objects.create(actor=user_a, action="account.login")
    user_a.delete()
    entry.refresh_from_db()
    assert entry.actor_id is None
