"""Module: admin.
"""
from django.contrib import admin
from .models import *

admin.site.register(Creditor)
admin.site.register(LoanAgreement)
admin.site.register(DebtDisbursement)
admin.site.register(DebtServiceSchedule)
admin.site.register(DebtServicePayment)
admin.site.register(GovernmentGuarantee)
