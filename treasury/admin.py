"""Module: admin.
"""
from django.contrib import admin
from .models import (
    GovernmentBankAccount,CashPosition,PaymentBatch,PaymentBatchItem,
    BankStatement,BankStatementLine,BankReconciliation,
    TreasuryCashForecast,TreasuryCashForecastLine,PaymentSchedule,
    TreasuryTransfer,BankStatementImport,ReconciliationException,
    DailyTreasuryPosition,
)

@admin.register(GovernmentBankAccount)
class GovernmentBankAccountAdmin(admin.ModelAdmin):
    """GovernmentBankAccountAdmin."""
    list_display=("account_code","bank_name","account_name","currency","account_type","organization","is_tsa_member","current_balance","status","last_reconciled_date")
    list_filter=("account_type","currency","is_tsa_member","status","organization")
    search_fields=("account_code","bank_name","account_name","account_number")

for model in [
    CashPosition,PaymentBatch,PaymentBatchItem,BankStatement,BankStatementLine,
    BankReconciliation,TreasuryCashForecast,TreasuryCashForecastLine,
    PaymentSchedule,TreasuryTransfer,BankStatementImport,
    ReconciliationException,DailyTreasuryPosition,
]:
    admin.site.register(model)
