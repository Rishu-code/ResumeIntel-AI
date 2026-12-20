from __future__ import annotations

from django.conf import settings
from django.core.validators import MaxValueValidator
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel


class CareerProfile(TimeStampedModel):
    class WorkMode(models.TextChoices):
        REMOTE = "remote", "Remote"
        HYBRID = "hybrid", "Hybrid"
        ONSITE = "onsite", "On site"
        ANY = "any", "Any"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="career_profile",
    )
    current_title = models.CharField(max_length=120, blank=True)
    years_experience = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(60)]
    )
    target_roles = models.JSONField(default=list, blank=True)
    preferred_locations = models.JSONField(default=list, blank=True)
    work_mode = models.CharField(max_length=16, choices=WorkMode.choices, default=WorkMode.ANY)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(years_experience__isnull=True) | Q(years_experience__lte=60),
                name="career_years_range",
            ),
        ]

    def __str__(self) -> str:
        return f"Career profile of {self.user_id}"


class CareerRoadmap(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ACTIVE = "active", "Active"
        ARCHIVED = "archived", "Archived"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="career_roadmaps",
    )
    title = models.CharField(max_length=200)
    target_role = models.CharField(max_length=120)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    target_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["owner", "status"], name="roadmap_owner_status_idx")]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "title"],
                condition=~Q(status="archived"),
                name="unique_open_roadmap_title_per_owner",
            ),
        ]

    def __str__(self) -> str:
        return self.title


class RoadmapMilestone(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In progress"
        DONE = "done", "Done"

    roadmap = models.ForeignKey(
        CareerRoadmap,
        on_delete=models.CASCADE,
        related_name="milestones",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, max_length=2000)
    position = models.PositiveIntegerField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    due_date = models.DateField(null=True, blank=True)
    skill = models.ForeignKey(
        "skills.Skill",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="roadmap_milestones",
    )
    resource = models.ForeignKey(
        "career.LearningResource",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="milestones",
    )

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(
                fields=["roadmap", "position"], name="unique_milestone_position"
            ),
            models.CheckConstraint(condition=Q(position__gte=1), name="milestone_position_min"),
        ]

    def __str__(self) -> str:
        return f"{self.position}. {self.title}"


class LearningResource(TimeStampedModel):
    """A curated learning link. Staff add these in the admin; nothing is generated.

    Only `verified` resources appear in roadmaps. The weekly link check (`check_learning_links`)
    sets the status from a live request.
    """

    class Status(models.TextChoices):
        UNVERIFIED = "unverified", "Unverified"
        VERIFIED = "verified", "Verified"
        BROKEN = "broken", "Broken"

    skill = models.ForeignKey(
        "skills.Skill",
        on_delete=models.CASCADE,
        related_name="learning_resources",
    )
    title = models.CharField(max_length=200)
    provider = models.CharField(max_length=120)
    url = models.URLField(max_length=500)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.UNVERIFIED)
    http_status = models.PositiveSmallIntegerField(null=True, blank=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["title"]
        constraints = [
            models.CheckConstraint(
                condition=Q(url__startswith="https://"),
                name="learning_resource_https_only",
            ),
        ]

    def __str__(self) -> str:
        return self.title


class ImprovementGoal(TimeStampedModel):
    """FR-602: a target for one resume, tracked across recorded cycles."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="improvement_goals",
    )
    resume = models.ForeignKey(
        "resumes.Resume",
        on_delete=models.CASCADE,
        related_name="improvement_goals",
    )
    target_role = models.CharField(max_length=120, blank=True)
    target_score = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(100)]
    )
    job = models.ForeignKey(
        "jobs.JobDescription",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="improvement_goals",
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(target_score__isnull=True) | Q(target_score__lte=100),
                name="improvement_goal_score_range",
            ),
        ]

    def __str__(self) -> str:
        return f"Goal for {self.resume_id}"


class ImprovementCycle(TimeStampedModel):
    """One scored snapshot of a goal's resume version. Positions run 1, 2, 3 ..."""

    goal = models.ForeignKey(
        ImprovementGoal,
        on_delete=models.CASCADE,
        related_name="cycles",
    )
    position = models.PositiveIntegerField()
    resume_version = models.ForeignKey(
        "resumes.ResumeVersion",
        on_delete=models.CASCADE,
        related_name="improvement_cycles",
    )
    overall_score = models.PositiveSmallIntegerField(validators=[MaxValueValidator(100)])
    match_score = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(100)]
    )
    category_scores = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["goal", "position"], name="unique_cycle_position"),
            models.CheckConstraint(condition=Q(position__gte=1), name="cycle_position_min"),
        ]

    def __str__(self) -> str:
        return f"Cycle {self.position} of {self.goal_id}"
