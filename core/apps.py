from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "core"

    def ready(self) -> None:
        # Connects the Celery signals that carry the request id.
        from . import observability  # noqa: F401
