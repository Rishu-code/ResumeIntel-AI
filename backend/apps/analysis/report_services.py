"""Creates stored PDF reports from completed analyses."""

from __future__ import annotations

import hashlib
import uuid
from typing import Any

from django.core.files.base import ContentFile

from apps.analysis.models import ResumeAnalysis, ResumeReport
from apps.analysis.reports import render_pdf, report_sections
from core.audit import record


def create_report(*, owner: Any, analysis: ResumeAnalysis) -> ResumeReport:
    pdf = render_pdf(report_sections(analysis))
    report = ResumeReport(
        owner=owner,
        analysis=analysis,
        sha256=hashlib.sha256(pdf).hexdigest(),
        size_bytes=len(pdf),
        rubric_version=analysis.score.formula_version,
    )
    report.file.save(f"{uuid.uuid4().hex}.pdf", ContentFile(pdf), save=False)
    report.save()
    record("report.generated", actor=owner, obj=report)
    return report
