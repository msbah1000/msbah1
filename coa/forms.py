"""Module: forms.
"""
from django import forms
from .models import (
    Account, AccountingDimension, ChartOfAccountsVersion,
    ClassificationCrosswalk, CodingBlockTemplate,
    CodingBlockValidationRule, GovernmentCodingBlock,
)

class AccountForm(forms.ModelForm):
    """AccountForm."""
    class Meta:
        """Meta."""
        model=Account
        fields="__all__"

class DimensionForm(forms.ModelForm):
    """DimensionForm."""
    class Meta:
        """Meta."""
        model=AccountingDimension
        fields="__all__"

class CoAVersionForm(forms.ModelForm):
    """CoAVersionForm."""
    class Meta:
        """Meta."""
        model=ChartOfAccountsVersion
        fields="__all__"

class CrosswalkForm(forms.ModelForm):
    """CrosswalkForm."""
    class Meta:
        """Meta."""
        model=ClassificationCrosswalk
        fields="__all__"

class CodingBlockTemplateForm(forms.ModelForm):
    """CodingBlockTemplateForm."""
    class Meta:
        """Meta."""
        model=CodingBlockTemplate
        fields="__all__"

class CodingBlockRuleForm(forms.ModelForm):
    """CodingBlockRuleForm."""
    class Meta:
        """Meta."""
        model=CodingBlockValidationRule
        fields="__all__"

class GovernmentCodingBlockForm(forms.ModelForm):
    """GovernmentCodingBlockForm."""
    class Meta:
        """Meta."""
        model=GovernmentCodingBlock
        fields="__all__"
