from django.apps import AppConfig


class AnalysisConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.analysis"
    verbose_name = "analysis"

    def ready(self) -> None:
        # Connects the signal that removes stored report files when their rows are deleted.
        from apps.analysis import signals  # noqa: F401
