"""Module: admin.
"""
from django.contrib import admin
from .models import DataExchangeJob

@admin.register(DataExchangeJob)
class DataExchangeJobAdmin(admin.ModelAdmin):
    """DataExchangeJobAdmin."""
    list_display = ("reference","dataset","direction","status","successful_rows","failed_rows","performed_by","created_at")
    list_filter = ("dataset","direction","status")
    search_fields = ("reference","original_filename","performed_by__username")
