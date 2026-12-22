"""Module: forms.
"""
from django import forms
from .models import Risk, AuditPlan, AuditEngagement, AuditFinding, CorrectiveAction, AnomalyRule

class RiskForm(forms.ModelForm):
    """RiskForm."""
    class Meta:
        """Meta."""
        model = Risk
        exclude = ["reference","created_by","created_at"]

class AuditPlanForm(forms.ModelForm):
    """AuditPlanForm."""
    class Meta:
        """Meta."""
        model = AuditPlan
        exclude = ["reference","prepared_by","approved_by","created_at"]

class AuditEngagementForm(forms.ModelForm):
    """AuditEngagementForm."""
    class Meta:
        """Meta."""
        model = AuditEngagement
        exclude = ["reference"]

class AuditFindingForm(forms.ModelForm):
    """AuditFindingForm."""
    class Meta:
        """Meta."""
        model = AuditFinding
        exclude = ["reference","created_by","created_at"]

class CorrectiveActionForm(forms.ModelForm):
    """CorrectiveActionForm."""
    class Meta:
        """Meta."""
        model = CorrectiveAction
        exclude = ["reference","verified_by"]

class AnomalyRuleForm(forms.ModelForm):
    """AnomalyRuleForm."""
    class Meta:
        """Meta."""
        model = AnomalyRule
        fields = "__all__"
