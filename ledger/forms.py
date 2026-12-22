"""Module: forms.
"""
from django import forms
from django.forms import inlineformset_factory
from .models import JournalEntry, JournalLine, PostingConfiguration

class JournalEntryForm(forms.ModelForm):
    """JournalEntryForm."""
    class Meta:
        """Meta."""
        model=JournalEntry
        fields=["date","period","description","organization","batch_reference"]

class JournalLineForm(forms.ModelForm):
    """JournalLineForm."""
    class Meta:
        """Meta."""
        model=JournalLine
        fields=["account","description","debit","credit","fund","programme","project","function","economic","funding_source","location","cost_centre","counterparty"]

JournalLineFormSet=inlineformset_factory(
    JournalEntry,JournalLine,form=JournalLineForm,extra=2,can_delete=True
)

class PostingConfigurationForm(forms.ModelForm):
    """PostingConfigurationForm."""
    class Meta:
        """Meta."""
        model=PostingConfiguration
        fields="__all__"
