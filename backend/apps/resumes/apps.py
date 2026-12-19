from django.apps import AppConfig


class ResumesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.resumes"
    verbose_name = "resumes"

    def ready(self) -> None:
        # Connects the signal that removes stored files when their rows are deleted.
        from apps.resumes import signals  # noqa: F401
