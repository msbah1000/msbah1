"""Module: admin.
"""
from django.contrib import admin
from .models import (
    ExternalSystem, IntegrationEndpoint, IntegrationCredentialReference,
    IntegrationMessage, IntegrationEvent, IntegrationMapping,
    WebhookSecurityProfile, DeadLetterMessage,
)

@admin.register(ExternalSystem)
class ExternalSystemAdmin(admin.ModelAdmin):
    """ExternalSystemAdmin."""
    list_display = ("code","name","system_type","status","supports_inbound","supports_outbound")
    list_filter = ("system_type","status")
    search_fields = ("code","name")

@admin.register(IntegrationMessage)
class IntegrationMessageAdmin(admin.ModelAdmin):
    """IntegrationMessageAdmin."""
    list_display = ("reference","endpoint","direction","status","correlation_id","received_at")
    list_filter = ("direction","status","endpoint__system")
    search_fields = ("reference","correlation_id","transaction_reference","idempotency_key")

admin.site.register(IntegrationEndpoint)
admin.site.register(IntegrationCredentialReference)
admin.site.register(IntegrationEvent)
admin.site.register(IntegrationMapping)
admin.site.register(WebhookSecurityProfile)
admin.site.register(DeadLetterMessage)
