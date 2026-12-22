"""Module: admin.
"""
from django.contrib import admin
from .models import Commitment, CommitmentAmendment, CommitmentLiquidation, BudgetControlLog

@admin.register(Commitment)
class CommitmentAdmin(admin.ModelAdmin):
    """CommitmentAdmin."""
    list_display = ("reference","organization","commitment_type","amount","liquidated_amount","status","created_at")
    list_filter = ("status","commitment_type","organization")
    search_fields = ("reference","description","beneficiary")

admin.site.register(CommitmentAmendment)
admin.site.register(CommitmentLiquidation)
admin.site.register(BudgetControlLog)
