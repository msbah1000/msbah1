"""Module: admin.
"""
from django.contrib import admin
from .models import *

admin.site.register(WorkflowDefinition)
admin.site.register(WorkflowStep)
admin.site.register(WorkflowInstance)
admin.site.register(WorkflowTask)
admin.site.register(WorkflowHistory)
admin.site.register(Delegation)
admin.site.register(EscalationRule)
admin.site.register(ElectronicApproval)
