"""Module: forms.
"""
from django import forms
from django.forms import inlineformset_factory
from .models import (
    BudgetCycle, BudgetCallCircular, MTEFCeiling, BudgetSubmission, BudgetSubmissionLine,
    BudgetNegotiation, CabinetCeiling, AppropriationAct, AppropriationLine,
    SupplementaryBudget, BudgetVirement, ApprovedEstimateBook
)

class BudgetCycleForm(forms.ModelForm):
    """BudgetCycleForm."""
    class Meta:
        """Meta."""
        model = BudgetCycle
        fields = ["fiscal_year","title","mtef_years","submission_deadline"]

class BudgetCallCircularForm(forms.ModelForm):
    """BudgetCallCircularForm."""
    class Meta:
        """Meta."""
        model = BudgetCallCircular
        exclude = ["reference","issued_by","issued_at"]

class MTEFCeilingForm(forms.ModelForm):
    """MTEFCeilingForm."""
    class Meta:
        """Meta."""
        model = MTEFCeiling
        fields = "__all__"

class BudgetSubmissionForm(forms.ModelForm):
    """BudgetSubmissionForm."""
    class Meta:
        """Meta."""
        model = BudgetSubmission
        exclude = ["reference","submitted_by","status","submitted_at","created_at"]

BudgetSubmissionLineFormSet = inlineformset_factory(
    BudgetSubmission, BudgetSubmissionLine,
    fields=["programme","account","economic_classification","activity","recurrent_amount","development_amount","year2_amount","year3_amount","justification"],
    extra=3, can_delete=True
)

class BudgetNegotiationForm(forms.ModelForm):
    """BudgetNegotiationForm."""
    class Meta:
        """Meta."""
        model = BudgetNegotiation
        exclude = ["reference","recorded_by","created_at"]

class CabinetCeilingForm(forms.ModelForm):
    """CabinetCeilingForm."""
    class Meta:
        """Meta."""
        model = CabinetCeiling
        exclude = ["approved_by"]

class AppropriationActForm(forms.ModelForm):
    """AppropriationActForm."""
    class Meta:
        """Meta."""
        model = AppropriationAct
        exclude = ["reference","created_by"]

AppropriationLineFormSet = inlineformset_factory(
    AppropriationAct, AppropriationLine,
    fields=["organization","programme","recurrent_amount","development_amount","total_amount"],
    extra=5, can_delete=True
)

class SupplementaryBudgetForm(forms.ModelForm):
    """SupplementaryBudgetForm."""
    class Meta:
        """Meta."""
        model = SupplementaryBudget
        exclude = ["reference","status","requested_by","approved_by","created_at"]

class BudgetVirementForm(forms.ModelForm):
    """BudgetVirementForm."""
    class Meta:
        """Meta."""
        model = BudgetVirement
        exclude = ["reference","status","requested_by","approved_by","created_at"]

class ApprovedEstimateBookForm(forms.ModelForm):
    """ApprovedEstimateBookForm."""
    class Meta:
        """Meta."""
        model = ApprovedEstimateBook
        exclude = ["reference","published_by"]
