"""Recruiter simulation workflow: run one simulation and store its result."""

from __future__ import annotations

from typing import Any

from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.interviews.models import RecruiterSimulation
from apps.interviews.recruiter import RECRUITER_VERSION, build_simulation
from core.audit import record


@transaction.atomic
def run_simulation(
    *, owner: Any, resume_version: Any, mode: str, job: Any | None = None
) -> RecruiterSimulation:
    text = (resume_version.content_text or "").strip()
    if not text:
        raise ValidationError({"resume_version": ["This resume version has no text to simulate."]})
    result = build_simulation(
        text,
        mode=mode,
        job_title=job.title if job else None,
        job_raw_text=job.raw_text if job else None,
    )
    simulation = RecruiterSimulation.objects.create(
        owner=owner,
        resume_version=resume_version,
        job=job,
        mode=mode,
        result=result,
        rubric_version=RECRUITER_VERSION,
    )
    record("recruiter.simulation_run", actor=owner, obj=simulation, metadata={"mode": mode})
    return simulation
