"""Module: admin.
"""
from django.contrib import admin
from .models import *
for model in [ReportDefinition,ReportRun,ConsolidationGroup,FinancialStatementLine,FinancialStatementAccountMap,InterEntityTransaction,ConsolidationRun,ConsolidationAdjustment,ConsolidationCertification]:
    admin.site.register(model)
