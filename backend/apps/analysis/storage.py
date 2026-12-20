"""Private storage for generated PDF reports. Outside static/media roots and served by no URL."""

from __future__ import annotations

import os

from django.conf import settings
from django.core.files.storage import FileSystemStorage


class PrivateReportStorage(FileSystemStorage):
    def __init__(self) -> None:
        super().__init__(
            base_url=None, file_permissions_mode=0o600, directory_permissions_mode=0o700
        )

    @property
    def base_location(self) -> str:  # type: ignore[override]
        return str(settings.RESUME_REPORT_ROOT)

    @property
    def location(self) -> str:  # type: ignore[override]
        return os.path.abspath(self.base_location)


def private_report_storage() -> PrivateReportStorage:
    return PrivateReportStorage()
