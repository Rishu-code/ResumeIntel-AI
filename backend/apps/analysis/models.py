"""Resume analysis results. Scores and findings are written only by the analysis pipeline."""

from __future__ import annotations

from django.conf import settings
from django.core.validators import MaxLengthValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from apps.analysis.storage import private_report_storage
from core.models import TimeStampedModel, UUIDModel
from core.validators import validate_not_blank_text


class ResumeAnalysis(TimeStampedModel):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="resume_analyses",
    )
    resume_version = models.ForeignKey(
        "resumes.ResumeVersion",
        on_delete=models.CASCADE,
        related_name="analyses",
    )
    target_job = models.ForeignKey(
        "jobs.JobDescription",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="analyses",
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.QUEUED, db_index=True
    )
    engine_version = models.CharField(max_length=32, blank=True)
    error_code = models.CharField(max_length=64, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["owner", "status"], name="analysis_owner_status_idx")]
        constraints = [
            models.CheckConstraint(
                condition=~Q(status="completed") | Q(completed_at__isnull=False),
                name="analysis_completed_has_timestamp",
            ),
        ]

    def __str__(self) -> str:
        return f"Analysis {self.pk} ({self.status})"


class ResumeScore(TimeStampedModel):
    analysis = models.OneToOneField(ResumeAnalysis, on_delete=models.CASCADE, related_name="score")
    overall = models.PositiveSmallIntegerField(
        validators=[MaxValueValidator(100)],
    )
    category_scores = models.JSONField(default=dict, blank=True)
    formula_version = models.CharField(max_length=16)
    confidence = models.PositiveSmallIntegerField(default=0, validators=[MaxValueValidator(100)])
    methodology = models.JSONField(default=dict, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(overall__gte=0) & Q(overall__lte=100),
                name="resume_score_range",
            ),
        ]

    def __str__(self) -> str:
        return f"Score {self.overall}"


class ResumeIssue(TimeStampedModel):
    class Severity(models.TextChoices):
        CRITICAL = "critical", "Critical"
        HIGH = "high", "High priority"
        MEDIUM = "medium", "Medium priority"
        LOW = "low", "Low priority"
        PASSED = "passed", "Passed"

    analysis = models.ForeignKey(ResumeAnalysis, on_delete=models.CASCADE, related_name="issues")
    issue_id = models.CharField(max_length=16, default="")
    severity = models.CharField(max_length=8, choices=Severity.choices)
    category = models.CharField(max_length=32)
    rule_code = models.CharField(max_length=64)
    confidence = models.CharField(max_length=8, blank=True)
    message = models.CharField(max_length=500, validators=[validate_not_blank_text])
    explanation = models.TextField(max_length=2000, blank=True)
    suggestion = models.TextField(max_length=2000, blank=True)
    source_text = models.TextField(max_length=500, blank=True)
    evidence_ref = models.CharField(max_length=120, blank=True)
    score_impact = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    section = models.ForeignKey(
        "resumes.ResumeSection",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="issues",
    )

    class Meta:
        ordering = ["issue_id"]
        indexes = [models.Index(fields=["analysis", "severity"], name="issue_analysis_sev_idx")]

    def __str__(self) -> str:
        return self.rule_code


class ResumeRecommendation(TimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"

    analysis = models.ForeignKey(
        ResumeAnalysis, on_delete=models.CASCADE, related_name="recommendations"
    )
    issue = models.ForeignKey(
        ResumeIssue,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recommendations",
    )
    priority = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    title = models.CharField(max_length=200)
    body = models.TextField(max_length=2000, validators=[validate_not_blank_text])
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)

    class Meta:
        ordering = ["priority", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(priority__gte=1) & Q(priority__lte=5),
                name="recommendation_priority_range",
            ),
        ]

    def __str__(self) -> str:
        return self.title


class ResumeEvidence(TimeStampedModel):
    """Links a claim in the analysis to the resume text that supports it."""

    analysis = models.ForeignKey(ResumeAnalysis, on_delete=models.CASCADE, related_name="evidence")
    recommendation = models.ForeignKey(
        ResumeRecommendation,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="evidence",
    )
    source_section = models.ForeignKey(
        "resumes.ResumeSection",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="evidence",
    )
    claim = models.CharField(max_length=500)
    quote = models.CharField(max_length=500, blank=True)
    verified = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]

    def __str__(self) -> str:
        return self.claim[:60]


class AgentExecution(TimeStampedModel):
    """Operational record of one AI agent run. Holds no prompt or resume content."""

    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="agent_executions",
    )
    analysis = models.ForeignKey(
        ResumeAnalysis,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="agent_runs",
    )
    agent_name = models.CharField(max_length=64)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.QUEUED)
    model_name = models.CharField(max_length=64, blank=True)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    cost_usd = models.DecimalField(max_digits=10, decimal_places=6, default=0)
    error_summary = models.CharField(max_length=500, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(cost_usd__gte=0), name="agent_cost_non_negative"),
        ]

    def __str__(self) -> str:
        return f"{self.agent_name} ({self.status})"


class GuestAnalysis(TimeStampedModel, UUIDModel):
    """Resume text submitted without an account. Kept only until `expires_at`, then purged.

    Rows are tied to a hashed guest token (a random, HttpOnly cookie) and a hashed client
    address, so the quota and lookups never store either value in plain text.
    """

    token_hash = models.CharField(max_length=64, db_index=True)
    ip_hash = models.CharField(max_length=64, blank=True, db_index=True)
    resume_text = models.TextField(
        validators=[MaxLengthValidator(20000), validate_not_blank_text],
    )
    status = models.CharField(
        max_length=16,
        choices=ResumeAnalysis.Status.choices,
        default=ResumeAnalysis.Status.QUEUED,
    )
    expires_at = models.DateTimeField(db_index=True)
    result = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["token_hash", "created_at"], name="guest_token_created_idx")
        ]

    def __str__(self) -> str:
        return f"Guest analysis {self.pk} ({self.status})"


class ResumeReport(TimeStampedModel):
    """A generated PDF for one completed analysis. The file lives in private storage."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="resume_reports",
    )
    analysis = models.ForeignKey(ResumeAnalysis, on_delete=models.CASCADE, related_name="reports")
    file = models.FileField(upload_to="reports/%Y/%m", storage=private_report_storage)
    sha256 = models.CharField(max_length=64)
    size_bytes = models.PositiveIntegerField()
    rubric_version = models.CharField(max_length=16)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Report {self.pk}"
