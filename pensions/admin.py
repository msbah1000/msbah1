"""Module: admin.
"""
from django.contrib import admin
from .models import *
for m in [PensionScheme,PensionMember,ContributionRecord,RetirementCase,GratuityCase,SurvivorBenefit,PensionPayrollRun,PensionPayrollEntry,PensionDeduction,PensionPaymentBatch]:
    admin.site.register(m)
