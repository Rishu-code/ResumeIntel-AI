"""Audits SEO metadata and content. Exits with an error when any error-level issue exists."""

from django.core.management.base import BaseCommand, CommandError

from apps.seo.audit import audit


class Command(BaseCommand):
    help = "Check titles, descriptions, H1s, FAQs and duplicates. Errors fail the command."

    def handle(self, *args: object, **options: object) -> None:
        issues = audit()
        for issue in issues:
            self.stdout.write(f"{issue.level.upper()} {issue.target} {issue.code}: {issue.message}")
        errors = [i for i in issues if i.level == "error"]
        self.stdout.write(f"{len(errors)} error(s), {len(issues) - len(errors)} warning(s)")
        if errors:
            raise CommandError("SEO audit found errors.")
