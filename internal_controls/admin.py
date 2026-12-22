"""Module: admin.
"""
from django.contrib import admin

from .models import (
    ControlRule,
    SegregationOfDutiesRule,
    ControlException,
    ComplianceRequirement,
    ComplianceAssessment,
    ControlEvidence,
)

admin.site.register(ControlRule)
admin.site.register(SegregationOfDutiesRule)
admin.site.register(ControlException)
admin.site.register(ComplianceRequirement)
admin.site.register(ComplianceAssessment)
admin.site.register(ControlEvidence)
