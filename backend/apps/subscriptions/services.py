"""Usage metering. Counts are recorded here; plan limits are not enforced yet."""

from __future__ import annotations

from datetime import date

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.subscriptions.models import UsageRecord


def current_period_start(today: date | None = None) -> date:
    day = today or timezone.now().date()
    return day.replace(day=1)


@transaction.atomic
def record_usage(owner: object, feature: str, amount: int = 1) -> UsageRecord:
    """Adds `amount` to the owner's counter for the feature in the current calendar month."""
    period = current_period_start()
    record, _ = UsageRecord.objects.select_for_update().get_or_create(
        owner=owner,
        feature=feature,
        period_start=period,
    )
    UsageRecord.objects.filter(pk=record.pk).update(count=F("count") + amount)
    record.refresh_from_db(fields=["count"])
    return record
