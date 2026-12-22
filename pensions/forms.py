"""Module: forms."""
from django import forms
from .models import *

class PensionSchemeForm(forms.ModelForm):
    """Class: Meta."""
    """Class: PensionSchemeForm."""
    class Meta: model = PensionScheme; fields = "__all__"
class PensionMemberForm(forms.ModelForm):
    """Class: Meta."""
    """Class: PensionMemberForm."""
    class Meta: model = PensionMember; fields = "__all__"
class ContributionRecordForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ContributionRecordForm."""
    class Meta: model = ContributionRecord; fields = "__all__"
class RetirementCaseForm(forms.ModelForm):
    """Class: Meta."""
    """Class: RetirementCaseForm."""
    class Meta: model = RetirementCase; exclude = ["reference","annual_pension","monthly_pension","gratuity_amount","lump_sum_amount","status","prepared_by","approved_by","created_at"]
class GratuityCaseForm(forms.ModelForm):
    """Class: Meta."""
    """Class: GratuityCaseForm."""
    class Meta: model = GratuityCase; exclude = ["reference","amount","status","prepared_by","approved_by"]
class SurvivorBenefitForm(forms.ModelForm):
    """Class: Meta."""
    """Class: SurvivorBenefitForm."""
    class Meta: model = SurvivorBenefit; exclude = ["reference","status","approved_by"]
class PensionPayrollRunForm(forms.ModelForm):
    """Class: Meta."""
    """Class: PensionPayrollRunForm."""
    class Meta: model = PensionPayrollRun; exclude = ["reference","gross_pension","deductions","net_pension","status","prepared_by","approved_by","created_at"]
class PensionDeductionForm(forms.ModelForm):
    """Class: Meta."""
    """Class: PensionDeductionForm."""
    class Meta: model = PensionDeduction; fields = "__all__"
class PensionPaymentBatchForm(forms.ModelForm):
    """Class: Meta."""
    """Class: PensionPaymentBatchForm."""
    class Meta: model = PensionPaymentBatch; exclude = ["reference","total_amount","status","created_by","approved_by","created_at"]
