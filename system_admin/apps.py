"""Module: apps.
"""
from django.apps import AppConfig

class SystemAdminConfig(AppConfig):
    """SystemAdminConfig."""
    default_auto_field = "django.db.models.BigAutoField"
    name = "system_admin"
