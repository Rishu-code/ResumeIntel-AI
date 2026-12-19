"""Creates SYNTHETIC development data. Every person, resume and job here is invented.

Refuses to run unless DEBUG is on, so it cannot be pointed at a production database by accident.
Re-running is safe: existing demo accounts are skipped.
"""

from __future__ import annotations

import secrets
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User, UserProfile
from apps.analysis.models import ResumeAnalysis
from apps.career.models import CareerProfile, CareerRoadmap, RoadmapMilestone
from apps.chatbot.models import ChatConversation, ChatMessage
from apps.cover_letters.models import CoverLetter
from apps.interviews.models import InterviewQuestion, InterviewSession
from apps.jobs.models import JobDescription, JobMatch, JobRequirement
from apps.notifications.models import Notification
from apps.resumes.models import Resume, ResumeSection, ResumeVersion
from apps.skills.models import Skill, UserSkill
from apps.subscriptions.models import Subscription

DEMO_LABEL = "[SYNTHETIC]"
DEMO_DOMAIN = "example.test"  # reserved for testing; never a real mailbox

SKILLS = [
    ("Python", "python", "language", ["py"]),
    ("Django", "django", "technical", []),
    ("PostgreSQL", "postgresql", "tool", ["postgres"]),
    ("Docker", "docker", "tool", []),
    ("REST API design", "rest-api-design", "technical", ["REST"]),
    ("Communication", "communication", "soft", []),
    ("Data analysis", "data-analysis", "domain", []),
    ("TypeScript", "typescript", "language", ["TS"]),
    ("React", "react", "technical", []),
    ("AWS certification", "aws-certification", "certification", ["AWS SAA"]),
]

RESUME_TEXT = """Alex Demo (synthetic)
Summary: Backend developer with examples of API work. Invented for development only.
Experience: Built internal reporting tools. Reduced a sample report time by an example 30%.
Skills: Python, Django, PostgreSQL
"""

JOB_TEXT = """Backend Engineer (synthetic posting)
We need Python and Django experience, PostgreSQL, and clear communication.
Nice to have: Docker and REST API design.
"""


class Command(BaseCommand):
    help = "Create synthetic demo accounts and records for local development."

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument(
            "--password",
            help="Password for the demo accounts. Generated and printed once if omitted.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        if not settings.DEBUG:
            raise CommandError("seed_dev_data only runs with DEBUG enabled (local development).")

        password = options.get("password") or secrets.token_urlsafe(12)
        self._seed_skills()
        created = []
        for letter in ("a", "b"):
            email = f"demo-{letter}@{DEMO_DOMAIN}"
            if User.objects.filter(email=email).exists():
                self.stdout.write(f"skipped {email} (already exists)")
                continue
            with transaction.atomic():
                self._seed_user(email, password, letter)
            created.append(email)

        if created:
            self.stdout.write(self.style.SUCCESS(f"Created: {', '.join(created)}"))
            if not options.get("password"):
                self.stdout.write(f"Generated password for the demo accounts: {password}")
        self.stdout.write(self.style.WARNING(f"All data is synthetic and labelled {DEMO_LABEL}."))

    def _seed_skills(self) -> None:
        for name, slug, category, aliases in SKILLS:
            Skill.objects.get_or_create(
                slug=slug,
                defaults={"name": name, "category": category, "aliases": aliases},
            )

    def _seed_user(self, email: str, password: str, letter: str) -> None:
        user = User.objects.create_user(email=email, password=password)
        # Demo accounts are verified so they can log in straight away (development only).
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])
        UserProfile.objects.create(user=user, display_name=f"Demo user {letter.upper()}")
        CareerProfile.objects.create(
            user=user,
            current_title=f"{DEMO_LABEL} Backend developer",
            years_experience=3,
            target_roles=["Backend engineer"],
        )
        now = timezone.now()
        Subscription.objects.create(
            owner=user,
            plan=Subscription.Plan.FREE,
            status=Subscription.Status.ACTIVE,
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )

        resume = Resume.objects.create(owner=user, title=f"{DEMO_LABEL} Resume {letter.upper()}")
        version = ResumeVersion.objects.create(
            resume=resume,
            version_number=1,
            source=ResumeVersion.Source.PASTED_TEXT,
            content_text=RESUME_TEXT,
            created_by=user,
        )
        ResumeSection.objects.create(
            version=version,
            position=1,
            kind=ResumeSection.Kind.SUMMARY,
            heading="Summary",
            body="Backend developer with examples of API work.",
        )

        job = JobDescription.objects.create(
            owner=user,
            title=f"{DEMO_LABEL} Backend Engineer",
            company="Example Co (synthetic)",
            raw_text=JOB_TEXT,
        )
        for position, text in enumerate(["Python and Django", "PostgreSQL"], start=1):
            JobRequirement.objects.create(job=job, position=position, text=text)

        ResumeAnalysis.objects.create(owner=user, resume_version=version, target_job=job)
        JobMatch.objects.create(owner=user, job=job, resume_version=version)

        for skill_slug, proficiency in (("python", 4), ("django", 3)):
            UserSkill.objects.create(
                owner=user,
                skill=Skill.objects.get(slug=skill_slug),
                proficiency=proficiency,
                source=UserSkill.Source.SELF_REPORTED,
            )

        roadmap = CareerRoadmap.objects.create(
            owner=user,
            title=f"{DEMO_LABEL} Path to senior backend",
            target_role="Senior backend engineer",
            status=CareerRoadmap.Status.DRAFT,
        )
        RoadmapMilestone.objects.create(
            roadmap=roadmap,
            position=1,
            title="Practice system design",
            status=RoadmapMilestone.Status.PENDING,
        )

        session = InterviewSession.objects.create(
            owner=user, job=job, role_title=f"{DEMO_LABEL} Backend Engineer"
        )
        InterviewQuestion.objects.create(
            session=session,
            position=1,
            category="experience",
            text="Describe a time you improved an API. (synthetic prompt)",
        )

        conversation = ChatConversation.objects.create(
            owner=user, title=f"{DEMO_LABEL} Resume questions", context_resume_version=version
        )
        ChatMessage.objects.create(
            conversation=conversation,
            role=ChatMessage.Role.USER,
            position=1,
            content="How can I make my summary clearer? (synthetic message)",
        )

        CoverLetter.objects.create(
            owner=user,
            title=f"{DEMO_LABEL} Letter",
            job=job,
            resume_version=version,
            body="Dear hiring team, this is a synthetic example letter.",
        )
        Notification.objects.create(
            owner=user,
            kind=Notification.Kind.SYSTEM,
            title=f"{DEMO_LABEL} Welcome to the demo data",
            body="These records are invented for local development.",
        )
