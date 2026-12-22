"""Module: admin."""
from django.contrib import admin
from .models import (
    Programme, BudgetVersion, BudgetCeiling, BudgetLine, BudgetSubmission,
    Appropriation, BudgetRelease, VirementRequest, SupplementaryBudget,
    BudgetDocumentSequence, WarrantRelease, BudgetActual,
    SubBudget, SubSubBudgetEntity
)

class BudgetLineInline(admin.TabularInline):
    """Class: BudgetLineInline."""
    model = BudgetLine
    extra = 0

@admin.register(BudgetVersion)
class BudgetVersionAdmin(admin.ModelAdmin):
    """Class: BudgetVersionAdmin."""
    list_display = ("fiscal_year", "name", "version_type", "status", "created_by")
    inlines = [BudgetLineInline]

@admin.register(WarrantRelease)
class WarrantReleaseAdmin(admin.ModelAdmin):
    """Class: WarrantReleaseAdmin."""
    list_display = ("reference", "fiscal_year", "organization", "release_date", "month", "amount", "status", "source_system")
    list_filter = ("fiscal_year", "status", "source_system")
    search_fields = ("reference", "notes", "source_id")

@admin.register(BudgetActual)
class BudgetActualAdmin(admin.ModelAdmin):
    """Class: BudgetActualAdmin."""
    list_display = ("fiscal_year", "organization", "account", "transaction_type", "period_month", "amount", "source_system")
    list_filter = ("fiscal_year", "transaction_type", "source_system")
    search_fields = ("source_ref", "notes")

admin.site.register(Programme)
admin.site.register(BudgetCeiling)
admin.site.register(BudgetSubmission)
admin.site.register(Appropriation)
admin.site.register(BudgetRelease)
admin.site.register(VirementRequest)
admin.site.register(SupplementaryBudget)
admin.site.register(BudgetDocumentSequence)


@admin.register(SubBudget)
class SubBudgetAdmin(admin.ModelAdmin):
    """Class: SubBudgetAdmin."""
    list_display = ("version", "code", "name", "organization", "parent", "allocated_amount", "active")
    list_filter = ("version", "active", "organization")
    search_fields = ("code", "name", "organization__name")
    raw_id_fields = ("parent",)


@admin.register(SubSubBudgetEntity)
class SubSubBudgetEntityAdmin(admin.ModelAdmin):
    """Class: SubSubBudgetEntityAdmin."""
    list_display = ("sub_budget", "code", "name", "organization", "account", "allocated_amount", "active")
    list_filter = ("sub_budget__version", "active", "organization", "account")
    search_fields = ("code", "name", "sub_budget__code", "account__code")
    raw_id_fields = ("sub_budget",)
