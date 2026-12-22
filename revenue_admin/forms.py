"""Module: forms."""
from django import forms
from .models import *

class TaxpayerForm(forms.ModelForm):
    """Class: Meta."""
    """Class: TaxpayerForm."""
    class Meta: model = Taxpayer; fields = "__all__"
class RevenueTypeForm(forms.ModelForm):
    """Class: Meta."""
    """Class: RevenueTypeForm."""
    class Meta: model = RevenueType; fields = "__all__"
class TaxDeclarationForm(forms.ModelForm):
    """Class: Meta."""
    """Class: TaxDeclarationForm."""
    class Meta: model = TaxDeclaration; exclude = ["reference","submitted_by","created_at","status"]
class TaxAssessmentForm(forms.ModelForm):
    """Class: Meta."""
    """Class: TaxAssessmentForm."""
    class Meta: model = TaxAssessment; exclude = ["reference","issued_by","created_at","amount_paid","status"]
class RevenuePaymentForm(forms.ModelForm):
    """Class: Meta."""
    """Class: RevenuePaymentForm."""
    class Meta: model = RevenuePayment; exclude = ["reference","recorded_by","created_at","status"]
class RevenueRefundForm(forms.ModelForm):
    """Class: Meta."""
    """Class: RevenueRefundForm."""
    class Meta: model = RevenueRefund; exclude = ["reference","status","requested_by","approved_by","created_at"]
class RevenueExemptionForm(forms.ModelForm):
    """Class: Meta."""
    """Class: RevenueExemptionForm."""
    class Meta: model = RevenueExemption; exclude = ["reference","status","approved_by","created_at"]
class CustomsEntryForm(forms.ModelForm):
    """Class: Meta."""
    """Class: CustomsEntryForm."""
    class Meta: model = CustomsEntry; exclude = ["reference","created_by","amount_paid","status"]
class NonTaxRevenueBillForm(forms.ModelForm):
    """Class: Meta."""
    """Class: NonTaxRevenueBillForm."""
    class Meta: model = NonTaxRevenueBill; exclude = ["reference","amount_paid","status","issued_by"]
class RevenueForecastForm(forms.ModelForm):
    """Class: Meta."""
    """Class: RevenueForecastForm."""
    class Meta: model = RevenueForecast; fields = "__all__"
class RevenueBankReconciliationForm(forms.ModelForm):
    """Class: Meta."""
    """Class: RevenueBankReconciliationForm."""
    class Meta: model = RevenueBankReconciliation; exclude = ["reference","prepared_by","status"]
