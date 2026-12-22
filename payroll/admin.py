"""Module: admin.
"""
from django.contrib import admin
from .models import *

admin.site.register(SalaryGrade)
admin.site.register(EstablishmentPost)
admin.site.register(Employee)
admin.site.register(AllowanceType)
admin.site.register(DeductionType)
admin.site.register(EmployeeAllowance)
admin.site.register(EmployeeDeduction)
admin.site.register(PayrollRun)
admin.site.register(PayrollEntry)
admin.site.register(PayrollValidationIssue)
admin.site.register(PayrollPaymentBatch)
admin.site.register(PayrollPaymentItem)
