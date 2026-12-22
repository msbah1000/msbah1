"""Module: consolidate_fy.
Consolidates the fiscal year: syncs budget actuals, posts TSA opening balance,
closes surplus/deficit to retained earnings, and generates financial statements.
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from decimal import Decimal

from ledger.models import FiscalYear, AccountingPeriod, JournalEntry, JournalLine
from treasury.models import GovernmentBankAccount
from coa.models import Account
from budget.models import BudgetLine, BudgetVersion
from reporting.services import (
    trial_balance, statement_of_financial_performance, statement_of_financial_position,
    budget_execution, treasury_cash_position
)
from ledger.services import create_source_journal, post_journal

ZERO = Decimal("0.00")


class Command(BaseCommand):
    """Command."""
    help = "Consolidate fiscal year: sync budget actuals, close surplus to equity, post TSA opening balance."

    def add_arguments(self, parser):
        parser.add_argument("--year", required=True, type=str, help="Fiscal year name (e.g. 2027)")
        parser.add_argument("--dry-run", action="store_true", help="Show what would be done without saving")
        parser.add_argument("--user", required=True, type=str, help="Username performing the consolidation")

    def handle(self, *args, **opts):
        year = opts["year"]
        dry_run = opts["dry_run"]
        username = opts["user"]

        from django.contrib.auth import get_user_model
        from organizations.models import OrganizationUnit
        User = get_user_model()
        user = User.objects.get(username=username)
        be00 = OrganizationUnit.objects.filter(be_code__isnull=False).first()
        if not be00:
            raise CommandError("No OrganizationUnit with a be_code exists.")

        fy = FiscalYear.objects.get(name=year)

        # 1. Sync BudgetLine.actual_amount from posted journal lines
        self.stdout.write("Step 1: Syncing budget actuals from posted journals...")
        budget_versions = BudgetVersion.objects.filter(fiscal_year=fy)
        synced = 0
        for bv in budget_versions:
            lines = BudgetLine.objects.filter(version=bv)
            for line in lines:
                # Sum actual postings for this account+organization from posted journals
                actual = JournalLine.objects.filter(
                    journal__status="posted",
                    journal__period__fiscal_year=fy,
                    journal__organization=line.organization,
                    account=line.account,
                ).aggregate(total=Sum("debit") - Sum("credit"))["total"] or ZERO
                if line.actual_amount != actual:
                    if not dry_run:
                        line.actual_amount = actual
                        line.save(update_fields=["actual_amount"])
                    synced += 1
        self.stdout.write("  Synced {} budget lines.".format(synced))

        # 2. Post TSA opening balance if not already posted
        self.stdout.write("Step 2: Checking TSA opening balance...")
        tsa = GovernmentBankAccount.objects.filter(account_code="TSA-001").first()
        if tsa:
            # Check if opening balance journal exists
            opening_exists = JournalEntry.objects.filter(
                source_module="opening_balance",
                source_reference="TSA-OPENING-{}".format(year),
                status="posted",
            ).exists()
            if not opening_exists and not dry_run:
                # Post opening balance: Debit TSA, Credit Opening Equity
                tsa_asset = Account.objects.get(code="1101")  # Treasury Single Account
                equity_acct = Account.objects.get(code="300000")  # Accumulated Fund (opening equity)
                period = AccountingPeriod.objects.filter(
                    fiscal_year=fy, is_open=True
                ).first()
                if period:
                    journal = create_source_journal(
                        organization=be00,
                        date=fy.start_date,
                        description="TSA Opening Balance - FY {}".format(year),
                        source_module="opening_balance",
                        source_reference="TSA-OPENING-{}".format(year),
                        user=user,
                        lines=[
                            {"account": tsa_asset, "debit": tsa.current_balance, "credit": ZERO,
                             "description": "TSA Opening Balance"},
                            {"account": equity_acct, "debit": ZERO, "credit": tsa.current_balance,
                             "description": "Opening Balance Equity"},
                        ],
                        auto_post=True,
                    )
                    self.stdout.write("  Posted TSA opening balance: D{:,.2f}".format(tsa.current_balance))
                else:
                    self.stdout.write(self.style.WARNING("  No open period found for opening balance."))
            else:
                self.stdout.write("  Opening balance already posted or dry-run.")

        # 3. Close surplus/deficit to retained earnings
        self.stdout.write("Step 3: Closing surplus/deficit to retained earnings...")
        sfp = statement_of_financial_performance(fiscal_year=fy)
        surplus = sfp["surplus_deficit"]
        if abs(surplus) > ZERO:
            ret_earnings = Account.objects.get(code="3104")  # Retained Earnings
            pnl_summary = Account.objects.get(code="3900")  # Profit & Loss Summary
            period = AccountingPeriod.objects.filter(
                fiscal_year=fy, is_open=True
            ).first()
            if period and not dry_run:
                # Close P&L: Debit/Credit P&L Summary, Credit/Debit Retained Earnings
                if surplus > 0:
                    # Surplus: Dr P&L Summary, Cr Retained Earnings
                    lines = [
                        {"account": pnl_summary, "debit": surplus, "credit": ZERO,
                         "description": "Close surplus to retained earnings"},
                        {"account": ret_earnings, "debit": ZERO, "credit": surplus,
                         "description": "Retained earnings - surplus"},
                    ]
                else:
                    # Deficit: Dr Retained Earnings, Cr P&L Summary
                    lines = [
                        {"account": ret_earnings, "debit": abs(surplus), "credit": ZERO,
                         "description": "Close deficit from retained earnings"},
                        {"account": pnl_summary, "debit": ZERO, "credit": abs(surplus),
                         "description": "Close P&L summary"},
                    ]
                journal = create_source_journal(
                    organization=be00,
                    date=fy.end_date,
                    description="Close surplus/deficit to retained earnings - FY {}".format(year),
                    source_module="year_end_close",
                    source_reference="YE-CLOSE-{}".format(year),
                    user=user,
                    lines=lines,
                    auto_post=True,
                )
                self.stdout.write("  Closed surplus/deficit of D{:,.2f} to retained earnings.".format(surplus))
            else:
                self.stdout.write("  Surplus/deficit of D{:,.2f} would be closed (dry-run).".format(surplus))
        else:
            self.stdout.write("  No surplus/deficit to close.")

        # 4. Re-run consolidation report
        self.stdout.write("Step 4: Post-consolidation verification...")
        tb = trial_balance(fiscal_year=fy)
        tb_dr = sum(r["debit"] for r in tb)
        tb_cr = sum(r["credit"] for r in tb)
        sfpos = statement_of_financial_position(fiscal_year=fy)
        ale_ok = abs(sfpos["assets"] - (sfpos["liabilities"] + sfpos["equity"])) < Decimal("0.01")

        rows, totals = budget_execution(fiscal_year=fy)

        print()
        print("=" * 60)
        print("POST-CONSOLIDATION VERIFICATION")
        print("=" * 60)
        print("Trial Balance Debits:  D{:>15,}".format(tb_dr))
        print("Trial Balance Credits: D{:>15,}".format(tb_cr))
        print("Trial Balance Balanced: {}".format(abs(tb_dr - tb_cr) < Decimal("0.01")))
        print("Assets:                 D{:>15,}".format(sfpos["assets"]))
        print("Liabilities:            D{:>15,}".format(sfpos["liabilities"]))
        print("Equity:                 D{:>15,}".format(sfpos["equity"]))
        print("A = L + E:              {}".format(ale_ok))
        print("Budget Approved:        D{:>15,}".format(totals["approved"]))
        print("Budget Actual:          D{:>15,}".format(totals["actual"]))
        print("=" * 60)

        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN - No changes were saved."))
        else:
            self.stdout.write(self.style.SUCCESS("Consolidation complete."))
