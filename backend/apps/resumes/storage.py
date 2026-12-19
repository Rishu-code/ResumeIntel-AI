"""Private file storage for uploaded resumes.

The root is outside the static and media roots and is not served by any URL. The root is read from
settings on every use, so tests and deployments can change it. Files are written with owner-only
permissions where the platform supports them.
"""

from __future__ import annotations

import os

from django.conf import settings
from django.core.files.storage import FileSystemStorage


class PrivateResumeStorage(FileSystemStorage):
    def __init__(self) -> None:
        super().__init__(
            base_url=None,
            file_permissions_mode=0o600,
            directory_permissions_mode=0o700,
        )

    @property
    def base_location(self) -> str:  # type: ignore[override]
        return str(settings.RESUME_UPLOAD_ROOT)

    @property
    def location(self) -> str:  # type: ignore[override]
        return os.path.abspath(self.base_location)


def private_resume_storage() -> PrivateResumeStorage:
    return PrivateResumeStorage()
