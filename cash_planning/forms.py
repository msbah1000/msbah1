"""Module: forms.
"""
from django import forms
from django.forms import inlineformset_factory
from .models import (
    CashPlan, CashPlanMonth, TreasuryCashForecast, CashWarrant,
    MonthlyRelease, ReleaseAllocation, TSAAllocationDecision
)

class CashPlanForm(forms.ModelForm):
    """CashPlanForm."""
    class Meta:
        """Meta."""
        model = CashPlan
        exclude = ["reference","prepared_by","approved_by","status","created_at"]

CashPlanMonthFormSet = inlineformset_factory(
    CashPlan, CashPlanMonth,
    fields=["month_number","amount","notes"],
    extra=3, can_delete=True
)

class TreasuryCashForecastForm(forms.ModelForm):
    """TreasuryCashForecastForm."""
    class Meta:
        """Meta."""
        model = TreasuryCashForecast
        exclude = ["reference","prepared_by","approved_by","status","created_at"]

class CashWarrantForm(forms.ModelForm):
    """CashWarrantForm."""
    class Meta:
        """Meta."""
        model = CashWarrant
        exclude = ["reference","amount_approved","amount_released","status","requested_by","approved_by","approved_at","released_at","created_at"]

class MonthlyReleaseForm(forms.ModelForm):
    """MonthlyReleaseForm."""
    class Meta:
        """Meta."""
        model = MonthlyRelease
        exclude = ["reference","status","approved_by","released_by","release_date","created_at"]

ReleaseAllocationFormSet = inlineformset_factory(
    MonthlyRelease, ReleaseAllocation,
    fields=["budget_line","amount"],
    extra=3, can_delete=True
)

class TSAAllocationDecisionForm(forms.ModelForm):
    """TSAAllocationDecisionForm."""
    class Meta:
        """Meta."""
        model = TSAAllocationDecision
        exclude = ["reference","prepared_by","approved_by","status","created_at"]
