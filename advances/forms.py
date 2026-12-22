"""Module: forms.
"""
from django import forms
from .models import AdvanceType, StaffAdvance, AdvanceRetirement, PettyCashFund, PettyCashTransaction, StaffClaim

class AdvanceTypeForm(forms.ModelForm):
    """AdvanceTypeForm."""
    class Meta:
        """Meta."""
        model = AdvanceType
        fields = "__all__"

class StaffAdvanceForm(forms.ModelForm):
    """StaffAdvanceForm."""
    class Meta:
        """Meta."""
        model = StaffAdvance
        exclude = [
            "reference","amount_approved","amount_paid","amount_retired",
            "commitment","payment_voucher","status","requested_by","approved_by","created_at"
        ]

class AdvanceRetirementForm(forms.ModelForm):
    """AdvanceRetirementForm."""
    class Meta:
        """Meta."""
        model = AdvanceRetirement
        exclude = ["reference","status","prepared_by","approved_by","created_at"]

class PettyCashFundForm(forms.ModelForm):
    """PettyCashFundForm."""
    class Meta:
        """Meta."""
        model = PettyCashFund
        fields = "__all__"

class PettyCashTransactionForm(forms.ModelForm):
    """PettyCashTransactionForm."""
    class Meta:
        """Meta."""
        model = PettyCashTransaction
        exclude = ["reference","processed_by","created_at"]

class StaffClaimForm(forms.ModelForm):
    """StaffClaimForm."""
    class Meta:
        """Meta."""
        model = StaffClaim
        exclude = ["reference","status","submitted_by","approved_by","created_at"]
