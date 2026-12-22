"""Module: forms.
"""
from django import forms
from .models import WorkflowDefinition, WorkflowStep, Delegation, EscalationRule

class WorkflowDefinitionForm(forms.ModelForm):
    """WorkflowDefinitionForm."""
    class Meta:
        """Meta."""
        model = WorkflowDefinition
        fields = "__all__"

class WorkflowStepForm(forms.ModelForm):
    """WorkflowStepForm."""
    class Meta:
        """Meta."""
        model = WorkflowStep
        fields = "__all__"

class DelegationForm(forms.ModelForm):
    """DelegationForm."""
    class Meta:
        """Meta."""
        model = Delegation
        fields = ["delegate","role","start_date","end_date","reason"]
        widgets = {
            "start_date": forms.DateTimeInput(attrs={"type":"datetime-local"}),
            "end_date": forms.DateTimeInput(attrs={"type":"datetime-local"}),
        }

class EscalationRuleForm(forms.ModelForm):
    """EscalationRuleForm."""
    class Meta:
        """Meta."""
        model = EscalationRule
        fields = "__all__"
