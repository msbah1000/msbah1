"""Module: forms.
"""
from django import forms
from django.forms import inlineformset_factory
from .models import (
    RevenueCategory, RevenueSource, Payer, RevenueAssessment,
    RevenueCollection, RevenueDeposit, RevenueDepositItem, RevenueReconciliation
)

class RevenueCategoryForm(forms.ModelForm):
    """RevenueCategoryForm."""
    class Meta:
        """Meta."""
        model = RevenueCategory
        fields = "__all__"

class RevenueSourceForm(forms.ModelForm):
    """RevenueSourceForm."""
    class Meta:
        """Meta."""
        model = RevenueSource
        fields = "__all__"

class PayerForm(forms.ModelForm):
    """PayerForm."""
    class Meta:
        """Meta."""
        model = Payer
        fields = "__all__"

class RevenueAssessmentForm(forms.ModelForm):
    """RevenueAssessmentForm."""
    class Meta:
        """Meta."""
        model = RevenueAssessment
        fields = ["payer","revenue_source","organization","fiscal_year","assessment_date","due_date","description","amount_due"]

class RevenueCollectionForm(forms.ModelForm):
    """RevenueCollectionForm."""
    class Meta:
        """Meta."""
        model = RevenueCollection
        fields = ["assessment","collection_date","amount","payment_method","external_reference","collection_point","bank_account"]

class RevenueDepositForm(forms.ModelForm):
    """RevenueDepositForm."""
    class Meta:
        """Meta."""
        model = RevenueDeposit
        fields = ["bank_account","deposit_date","bank_reference"]

RevenueDepositItemFormSet = inlineformset_factory(
    RevenueDeposit, RevenueDepositItem,
    fields=["collection","amount"], extra=3, can_delete=True
)

class RevenueReconciliationForm(forms.ModelForm):
    """RevenueReconciliationForm."""
    class Meta:
        """Meta."""
        model = RevenueReconciliation
        fields = ["deposit","bank_statement","expected_amount","banked_amount","difference"]
