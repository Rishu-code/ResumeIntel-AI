"""Loads the pilot role pages as drafts. Publishing stays a staff action in the admin."""

from django.core.management.base import BaseCommand

from apps.seo.pilot_content import load_pilot_pages


class Command(BaseCommand):
    help = "Create or update the pilot role pages as drafts. Published pages are not changed."

    def handle(self, *args: object, **options: object) -> None:
        result = load_pilot_pages()
        self.stdout.write(
            f"created={len(result.created)} updated={len(result.updated)} "
            f"skipped_published={len(result.skipped_published)}"
        )
        for slug in result.skipped_published:
            self.stdout.write(f"skipped (already published): {slug}")
