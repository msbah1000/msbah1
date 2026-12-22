"""Module: admin.
"""
from django.contrib import admin
from .models import *
for m in [FiscalYear,AccountingPeriod,PostingConfiguration,JournalEntry,JournalLine,LedgerCloseChecklist]:
    admin.site.register(m)
