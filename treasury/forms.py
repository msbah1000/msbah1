"""Module: forms.
"""
from django import forms
from django.forms import inlineformset_factory
from .models import (
    GovernmentBankAccount, PaymentBatch, PaymentBatchItem,
    BankStatement, BankStatementLine, BankReconciliation,
    TreasuryCashForecast, TreasuryCashForecastLine,
    PaymentSchedule, TreasuryTransfer, BankStatementImport,
)

class GovernmentBankAccountForm(forms.ModelForm):
    """GovernmentBankAccountForm."""
    class Meta:
        """Meta."""
        model=GovernmentBankAccount
        fields="__all__"

class PaymentBatchForm(forms.ModelForm):
    """PaymentBatchForm."""
    class Meta:
        """Meta."""
        model=PaymentBatch
        fields=["bank_account","batch_date","description"]

PaymentBatchItemFormSet=inlineformset_factory(
    PaymentBatch,PaymentBatchItem,fields=["voucher","amount"],extra=3,can_delete=True
)

class BankStatementForm(forms.ModelForm):
    """BankStatementForm."""
    class Meta:
        """Meta."""
        model=BankStatement
        fields=["bank_account","statement_date","opening_balance","closing_balance"]

BankStatementLineFormSet=inlineformset_factory(
    BankStatement,BankStatementLine,
    fields=["transaction_date","value_date","bank_reference","description","debit","credit"],
    extra=5,can_delete=True
)

class BankReconciliationForm(forms.ModelForm):
    """BankReconciliationForm."""
    class Meta:
        """Meta."""
        model=BankReconciliation
        fields=[
            "bank_account","statement","reconciliation_date","book_balance",
            "statement_balance","outstanding_payments","deposits_in_transit",
            "other_adjustments","adjusted_bank_balance","difference"
        ]

class TreasuryCashForecastForm(forms.ModelForm):
    """TreasuryCashForecastForm."""
    class Meta:
        """Meta."""
        model=TreasuryCashForecast
        exclude=["reference","prepared_by","approved_by","approved_at","created_at"]

TreasuryCashForecastLineFormSet=inlineformset_factory(
    TreasuryCashForecast,TreasuryCashForecastLine,
    fields=["cash_date","line_type","category","description","amount","source_module","source_reference"],
    extra=4,can_delete=True
)

class PaymentScheduleForm(forms.ModelForm):
    """PaymentScheduleForm."""
    class Meta:
        """Meta."""
        model=PaymentSchedule
        exclude=["reference","scheduled_by","approved_by","status","created_at"]

class TreasuryTransferForm(forms.ModelForm):
    """TreasuryTransferForm."""
    class Meta:
        """Meta."""
        model=TreasuryTransfer
        exclude=[
            "reference","status","prepared_by","approved_by","executed_by",
            "submitted_at","approved_at","executed_at","journal"
        ]

class BankStatementImportForm(forms.ModelForm):
    """BankStatementImportForm."""
    class Meta:
        """Meta."""
        model=BankStatementImport
        fields=["bank_account","source_format","source_file"]
