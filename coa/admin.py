"""Module: admin.
"""
from django.contrib import admin
from .models import (
    Account, AccountingDimension, ChartOfAccountsVersion,
    ClassificationCrosswalk, CodingBlockTemplate,
    CodingBlockValidationRule, GovernmentCodingBlock,
)

@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    """AccountAdmin."""
    list_display=("code","name","account_type","normal_balance","is_control_account","posting_allowed","active")
    list_filter=("account_type","is_control_account","posting_allowed","active","coa_version")
    search_fields=("code","name","gfs_code","ipsas_mapping")

@admin.register(AccountingDimension)
class AccountingDimensionAdmin(admin.ModelAdmin):
    """AccountingDimensionAdmin."""
    list_display=("dimension_type","code","name","organization","level","active")
    list_filter=("dimension_type","organization","active")
    search_fields=("code","name")

admin.site.register(ChartOfAccountsVersion)
admin.site.register(ClassificationCrosswalk)
admin.site.register(CodingBlockTemplate)
admin.site.register(CodingBlockValidationRule)
admin.site.register(GovernmentCodingBlock)
