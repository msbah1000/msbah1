"""Module: admin.
"""
from django.contrib import admin
from .models import *

admin.site.register(Donor)
admin.site.register(Project)
admin.site.register(FundingAgreement)
admin.site.register(ProjectDisbursement)
admin.site.register(ProjectMilestone)
admin.site.register(ProjectExpenditure)
admin.site.register(ProjectProgressReport)
