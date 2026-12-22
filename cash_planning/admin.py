"""Module: admin.
"""
from django.contrib import admin
from .models import *
admin.site.register(CashPlan)
admin.site.register(CashPlanMonth)
admin.site.register(TreasuryCashForecast)
admin.site.register(CashWarrant)
admin.site.register(MonthlyRelease)
admin.site.register(ReleaseAllocation)
admin.site.register(TSAAllocationDecision)
