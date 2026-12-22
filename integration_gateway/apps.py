"""Module: apps.
"""
from django.apps import AppConfig

class IntegrationGatewayConfig(AppConfig):
    """IntegrationGatewayConfig."""
    default_auto_field = "django.db.models.BigAutoField"
    name = "integration_gateway"
    verbose_name = "Government API Gateway & Interoperability"
