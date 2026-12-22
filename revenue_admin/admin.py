"""Module: admin.
"""
from django.contrib import admin
from .models import *
for m in [Taxpayer,RevenueType,TaxDeclaration,TaxAssessment,RevenuePayment,PaymentAllocation,RevenueArrear,RevenueRefund,RevenueExemption,CustomsEntry,NonTaxRevenueBill,RevenueForecast,RevenueBankReconciliation]:
    admin.site.register(m)
