"""Module: admin.
"""
from django.contrib import admin
from .models import *

admin.site.register(RevenueCategory)
admin.site.register(RevenueSource)
admin.site.register(Payer)
admin.site.register(RevenueAssessment)
admin.site.register(RevenueCollection)
admin.site.register(RevenueReceipt)
admin.site.register(RevenueDeposit)
admin.site.register(RevenueDepositItem)
admin.site.register(RevenueReconciliation)
