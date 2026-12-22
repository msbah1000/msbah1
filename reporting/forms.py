"""Module: forms."""
from django import forms
from .models import ConsolidationGroup,ConsolidationRun,ConsolidationAdjustment,FinancialStatementLine,FinancialStatementAccountMap,ConsolidationCertification
class ConsolidationGroupForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ConsolidationGroupForm."""
    class Meta: model=ConsolidationGroup; fields='__all__'
class ConsolidationRunForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ConsolidationRunForm."""
    class Meta: model=ConsolidationRun; exclude=['reference','status','prepared_by','reviewed_by','approved_by','reviewed_at','approved_at','created_at']
class ConsolidationAdjustmentForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ConsolidationAdjustmentForm."""
    class Meta: model=ConsolidationAdjustment; exclude=['run','created_by','created_at']
class FinancialStatementLineForm(forms.ModelForm):
    """Class: Meta."""
    """Class: FinancialStatementLineForm."""
    class Meta: model=FinancialStatementLine; fields='__all__'
class FinancialStatementAccountMapForm(forms.ModelForm):
    """Class: Meta."""
    """Class: FinancialStatementAccountMapForm."""
    class Meta: model=FinancialStatementAccountMap; fields='__all__'
class ConsolidationCertificationForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ConsolidationCertificationForm."""
    class Meta: model=ConsolidationCertification; exclude=['run','certified_by','certified_at']
