"""Module: admin.
"""
from django.contrib import admin
from .models import (
    YearEndChecklist, PeriodCloseRecord, FiscalYearCloseRecord,
    AppropriationSnapshot, FinancialStatementNote, FinancialStatementSnapshot
)

admin.site.register(YearEndChecklist)
admin.site.register(PeriodCloseRecord)
admin.site.register(FiscalYearCloseRecord)
admin.site.register(AppropriationSnapshot)
admin.site.register(FinancialStatementNote)
admin.site.register(FinancialStatementSnapshot)
