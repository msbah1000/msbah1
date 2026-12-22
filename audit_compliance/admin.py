"""Module: admin.
"""
from django.contrib import admin
from .models import *

admin.site.register(Risk)
admin.site.register(AuditPlan)
admin.site.register(AuditEngagement)
admin.site.register(AuditFinding)
admin.site.register(CorrectiveAction)
admin.site.register(AnomalyRule)
admin.site.register(AnomalyAlert)
