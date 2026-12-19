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
