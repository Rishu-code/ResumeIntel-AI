"""Checks every learning link over HTTPS. Run weekly from cron or a scheduler.

Example: DJANGO_ENV=production uv run python manage.py check_learning_links
"""

from django.core.management.base import BaseCommand

from apps.career.link_checker import check_all


class Command(BaseCommand):
    help = "Re-check learning resource links and update their verified status."

    def handle(self, *args: object, **options: object) -> None:
        counts = check_all()
        self.stdout.write(
            f"checked={counts['checked']} verified={counts['verified']} "
            f"broken={counts['broken']} unverified={counts['unverified']}"
        )
