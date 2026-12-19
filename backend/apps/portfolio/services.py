from __future__ import annotations

from typing import Any

from django.db import transaction

from apps.portfolio.models import PortfolioAnalysis
from apps.subscriptions.models import UsageRecord
from apps.subscriptions.services import record_usage
from core.audit import record


@transaction.atomic
def queue_portfolio_analysis(*, owner: Any, url: str) -> PortfolioAnalysis:
    analysis = PortfolioAnalysis.objects.create(owner=owner, url=url)
    record_usage(owner, UsageRecord.Feature.PORTFOLIO_ANALYSIS)
    record("portfolio_analysis.queued", actor=owner, obj=analysis)
    return analysis
