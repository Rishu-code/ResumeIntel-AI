"""Data export: everything the signed-in account owns, as one JSON document.

Only rows the user owns are included (every queryset filters on the owner). Password hashes,
session data and other people's content never appear. Each section is a list of plain rows
with the model's concrete fields, so a new field shows up without changing this module.
"""

from __future__ import annotations

from typing import Any

from django.utils import timezone

from apps.accounts.models import User, UserProfile
from apps.analysis.models import ResumeAnalysis
from apps.career.models import CareerProfile, CareerRoadmap
from apps.chatbot.models import ChatConversation, ChatMessage
from apps.interviews.models import InterviewSession
from apps.jobs.models import JobDescription, JobRequirement
from apps.resumes.models import Resume, ResumeSection, ResumeVersion
from apps.skills.models import UserSkill
from apps.subscriptions.models import Subscription


def _rows(queryset: Any) -> list[dict[str, Any]]:
    model = queryset.model
    fields = [field.attname for field in model._meta.concrete_fields]
    return [{name: getattr(obj, name) for name in fields} for obj in queryset]


def export_user_data(user: User) -> dict[str, Any]:
    data: dict[str, Any] = {
        "account": {
            "id": user.pk,
            "email": user.email,
            "email_verified_at": user.email_verified_at,
            "date_joined": user.date_joined,
        },
        "sections": {
            "profile": _rows(UserProfile.objects.filter(user=user)),
            "career_profile": _rows(CareerProfile.objects.filter(user=user)),
            "resumes": _rows(Resume.all_objects.filter(owner=user)),
            "resume_versions": _rows(ResumeVersion.objects.filter(resume__owner=user)),
            "resume_sections": _rows(ResumeSection.objects.filter(version__resume__owner=user)),
            "skills": _rows(UserSkill.objects.filter(owner=user)),
            "career_roadmaps": _rows(CareerRoadmap.objects.filter(owner=user)),
            "job_descriptions": _rows(JobDescription.objects.filter(owner=user)),
            "job_requirements": _rows(JobRequirement.objects.filter(job__owner=user)),
            "resume_analyses": _rows(ResumeAnalysis.objects.filter(owner=user)),
            "interview_sessions": _rows(InterviewSession.objects.filter(owner=user)),
            "chat_conversations": _rows(ChatConversation.objects.filter(owner=user)),
            "chat_messages": _rows(ChatMessage.objects.filter(conversation__owner=user)),
            "subscriptions": _rows(Subscription.objects.filter(owner=user)),
        },
    }
    data["exported_at"] = timezone.now()
    return data
