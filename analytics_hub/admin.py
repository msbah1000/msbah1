"""Module: admin.
"""
from django.contrib import admin
from .models import KPIModel,AnalyticsSnapshot,KPIResult,FiscalDataMart,BudgetExecutionMart,PublicDataExtract,DashboardDefinition
admin.site.register(KPIModel)
admin.site.register(AnalyticsSnapshot)
admin.site.register(KPIResult)
admin.site.register(FiscalDataMart)
admin.site.register(BudgetExecutionMart)
admin.site.register(PublicDataExtract)
admin.site.register(DashboardDefinition)
