"""Module: forms.
"""
from django import forms
from .models import Creditor, LoanAgreement, DebtDisbursement, DebtServiceSchedule, DebtServicePayment, GovernmentGuarantee

class CreditorForm(forms.ModelForm):
    """CreditorForm."""
    class Meta:
        """Meta."""
        model = Creditor
        fields = "__all__"

class LoanAgreementForm(forms.ModelForm):
    """LoanAgreementForm."""
    class Meta:
        """Meta."""
        model = LoanAgreement
        exclude = ["reference","created_by","created_at"]

class DebtDisbursementForm(forms.ModelForm):
    """DebtDisbursementForm."""
    class Meta:
        """Meta."""
        model = DebtDisbursement
        exclude = ["reference","recorded_by","created_at","local_currency_amount"]

class DebtServiceScheduleForm(forms.ModelForm):
    """DebtServiceScheduleForm."""
    class Meta:
        """Meta."""
        model = DebtServiceSchedule
        exclude = ["principal_paid","interest_paid","fees_paid","status"]

class DebtServicePaymentForm(forms.ModelForm):
    """DebtServicePaymentForm."""
    class Meta:
        """Meta."""
        model = DebtServicePayment
        exclude = ["reference","processed_by","created_at","posted_to_ledger"]

class GovernmentGuaranteeForm(forms.ModelForm):
    """GovernmentGuaranteeForm."""
    class Meta:
        """Meta."""
        model = GovernmentGuarantee
        exclude = ["reference","created_by","created_at"]
