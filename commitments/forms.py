"""Module: forms.
"""
from django import forms
from .models import Commitment, CommitmentLiquidation

class CommitmentForm(forms.ModelForm):
    """CommitmentForm."""
    class Meta:
        """Meta."""
        model = Commitment
        fields = ["organization","fiscal_year","budget_line","commitment_type","description","beneficiary","amount","source_reference"]

class CommitmentLiquidationForm(forms.ModelForm):
    """CommitmentLiquidationForm."""
    class Meta:
        """Meta."""
        model = CommitmentLiquidation
        fields = ["amount","source_module","source_reference","remarks"]
