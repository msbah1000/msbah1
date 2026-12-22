"""Module: apps.
"""
from django.apps import AppConfig


class DataImportsConfig(AppConfig):
    """DataImportsConfig."""
    default_auto_field = "django.db.models.BigAutoField"
    name = "data_imports"
