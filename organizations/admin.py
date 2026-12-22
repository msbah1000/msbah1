"""Module: admin.
"""
from django.contrib import admin
from .models import OrganizationUnit

@admin.register(OrganizationUnit)
class OrganizationUnitAdmin(admin.ModelAdmin):
    """OrganizationUnitAdmin."""
    list_display = ("be_code","code","name","unit_type","is_payment_centre","active")
    list_filter = ("unit_type","is_payment_centre","active")
    search_fields = ("be_code","code","name")
    ordering = ("be_code","code")
