"""Module: apps.
"""
from django.apps import AppConfig

class CoreConfig(AppConfig):
    """CoreConfig."""
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"

    def ready(self):
        """ready."""
        from . import signals  # noqa
