from django.apps import AppConfig


class LaunchReadinessConfig(AppConfig):
    name = "django_launch_readiness"
    verbose_name = "Launch readiness"

    def ready(self):
        from . import checks  # noqa: F401  registers the system checks
