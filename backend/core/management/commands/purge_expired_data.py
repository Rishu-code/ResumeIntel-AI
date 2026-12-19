"""Reports records past their retention window; with --execute it deletes them.

Retention windows come from settings.DATA_RETENTION.
"""

from __future__ import annotations

from typing import Any

from django.core.management.base import BaseCommand

from core.retention import purge_expired


class Command(BaseCommand):
    help = "Report records past their retention window. Deletes only with --execute."

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument(
            "--execute",
            action="store_true",
            help="Delete the records. Without this flag the command only reports.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        execute = bool(options["execute"])
        results = purge_expired(dry_run=not execute)
        mode = "DELETED" if execute else "would delete (dry run)"
        for result in results:
            self.stdout.write(f"{result.name:<24} {result.count:>8}  {mode}")
        total = sum(result.count for result in results)
        self.stdout.write(self.style.SUCCESS(f"Total: {total}"))
