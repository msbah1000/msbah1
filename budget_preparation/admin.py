"""Module: admin.
"""
from django.contrib import admin
from .models import *
admin.site.register(BudgetCycle)
admin.site.register(BudgetCallCircular)
admin.site.register(MTEFCeiling)
admin.site.register(BudgetSubmission)
admin.site.register(BudgetSubmissionLine)
admin.site.register(BudgetNegotiation)
admin.site.register(CabinetCeiling)
admin.site.register(AppropriationAct)
admin.site.register(AppropriationLine)
admin.site.register(SupplementaryBudget)
admin.site.register(BudgetVirement)
admin.site.register(ApprovedEstimateBook)
