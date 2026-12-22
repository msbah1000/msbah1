"""Module: tests.
"""
from datetime import date
from decimal import Decimal

from django.test import TestCase

from accounts.models import User
from organizations.models import OrganizationUnit
from coa.models import Account
from ledger.models import (
    FiscalYear,
    AccountingPeriod,
    JournalEntry,
    JournalLine,
)
from ledger.services import post_journal

from reporting.models import (
    ConsolidationGroup,
    ConsolidationRun,
    FinancialStatementLine,
    FinancialStatementAccountMap,
    ConsolidationCertification,
)

from reporting.services import (
    mapped_financial_statement,
    review_consolidation,
    approve_consolidation,
    statement_of_financial_performance,
    statement_of_financial_position,
)


class StatutoryReportingTests(TestCase):
    """StatutoryReportingTests."""

    def setUp(self):
        """setUp."""
        self.finance = OrganizationUnit.objects.create(
            code="12", name="Ministry of Finance", unit_type="ministry", be_code="01",
        )
        self.agd = OrganizationUnit.objects.create(
            code="120303",
            name="Accountant General's Department",
            unit_type="department",
            parent=self.finance,
        )

        self.mda = OrganizationUnit.objects.create(
            code="M01",
            name="Ministry One",
            unit_type="ministry",
            be_code="02",
        )

        self.mda2 = OrganizationUnit.objects.create(
            code="M02",
            name="Ministry Two",
            unit_type="ministry",
            be_code="03",
        )

        self.prep = User.objects.create_user(
            username="prep",
            password="Passw0rd!!",
            organization=self.agd,
        )

        self.rev = User.objects.create_user(
            username="rev",
            password="Passw0rd!!",
            organization=self.agd,
        )

        self.app = User.objects.create_user(
            username="app",
            password="Passw0rd!!",
            organization=self.agd,
        )

        self.fy = FiscalYear.objects.create(
            name="2026",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
            is_current=True,
            is_closed=False,
        )

        self.period = AccountingPeriod.objects.create(
            fiscal_year=self.fy,
            period_no=1,
            name="January",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 31),
            is_open=True,
        )

        self.revacct = Account.objects.create(
            code="4001",
            name="Revenue",
            account_type="revenue",
            normal_balance="credit",
            posting_allowed=True,
        )

        self.expacct = Account.objects.create(
            code="5001",
            name="Expense",
            account_type="expense",
            normal_balance="debit",
            posting_allowed=True,
        )

        perf_rev = FinancialStatementLine.objects.create(
            statement_type="sfp_perf",
            code="REV",
            name="Revenue",
            sequence=1,
            sign=-1,
        )

        perf_exp = FinancialStatementLine.objects.create(
            statement_type="sfp_perf",
            code="EXP",
            name="Expense",
            sequence=2,
            sign=1,
        )

        FinancialStatementAccountMap.objects.create(
            line=perf_rev,
            account=self.revacct,
        )

        FinancialStatementAccountMap.objects.create(
            line=perf_exp,
            account=self.expacct,
        )

    def test_mapped_statement_uses_posted_ledger(self):
        """Test: mapped statement uses posted ledger."""
        journal = JournalEntry.objects.create(
            reference="J1",
            date=date(2026, 1, 10),
            period=self.period,
            description="Financial statement test",
            organization=self.mda,
            status="approved",
            created_by=self.prep,
            approved_by=self.rev,
        )

        JournalLine.objects.create(
            journal=journal,
            account=self.expacct,
            debit=Decimal("100.00"),
            credit=Decimal("0.00"),
        )

        JournalLine.objects.create(
            journal=journal,
            account=self.revacct,
            debit=Decimal("0.00"),
            credit=Decimal("100.00"),
        )

        post_journal(journal, self.app)

        journal.refresh_from_db()

        self.assertEqual(journal.status, "posted")
        self.assertEqual(
            journal.total_debit,
            journal.total_credit,
        )

        rows = mapped_financial_statement(
            "sfp_perf",
            self.fy,
            self.mda,
        )

        amounts = {
            row["line"].code: row["amount"]
            for row in rows
        }

        self.assertEqual(
            amounts["REV"],
            Decimal("100.00"),
        )

        self.assertEqual(
            amounts["EXP"],
            Decimal("100.00"),
        )

    def test_position_statement_includes_current_period_surplus_in_net_assets(self):
        """Test: unclosed current-period surplus appears in balance-sheet net assets."""
        asset_account = Account.objects.create(
            code="1001",
            name="Cash",
            account_type="asset",
            normal_balance="debit",
            posting_allowed=True,
        )

        journal = JournalEntry.objects.create(
            reference="J-BS-1",
            date=date(2026, 1, 10),
            period=self.period,
            description="Revenue receipt",
            organization=self.mda,
            status="approved",
            created_by=self.prep,
            approved_by=self.rev,
        )
        JournalLine.objects.create(
            journal=journal,
            account=asset_account,
            debit=Decimal("75000.00"),
            credit=Decimal("0.00"),
        )
        JournalLine.objects.create(
            journal=journal,
            account=self.revacct,
            debit=Decimal("0.00"),
            credit=Decimal("75000.00"),
        )
        post_journal(journal, self.app)

        performance = statement_of_financial_performance(self.fy, self.mda)
        position = statement_of_financial_position(self.fy, self.mda)

        self.assertEqual(performance["surplus_deficit"], Decimal("75000.00"))
        self.assertEqual(position["assets"], Decimal("75000.00"))
        self.assertEqual(position["liabilities"], Decimal("0.00"))
        self.assertEqual(position["equity"], Decimal("75000.00"))
        self.assertEqual(position["net_assets"], Decimal("75000.00"))

    def test_consolidation_review_requires_balanced_adjustments(self):
        """Test: consolidation review requires balanced adjustments."""
        group = ConsolidationGroup.objects.create(
            code="GOV",
            name="Government",
        )

        group.organizations.set(
            [self.mda, self.mda2]
        )

        run = ConsolidationRun.objects.create(
            reference="CON-1",
            group=group,
            fiscal_year=self.fy,
            period=self.period,
            prepared_by=self.prep,
            status="prepared",
        )

        from reporting.models import ConsolidationAdjustment

        ConsolidationAdjustment.objects.create(
            run=run,
            adjustment_type="other",
            description="Unbalanced",
            account=self.expacct,
            debit=Decimal("10.00"),
            credit=Decimal("0.00"),
            created_by=self.prep,
        )

        with self.assertRaises(ValueError):
            review_consolidation(
                run,
                self.rev,
            )

    def test_final_approval_requires_complete_certification(self):
        """Test: final approval requires complete certification."""
        group = ConsolidationGroup.objects.create(
            code="GOV2",
            name="Government 2",
        )

        group.organizations.set(
            [self.mda, self.mda2]
        )

        run = ConsolidationRun.objects.create(
            reference="CON-2",
            group=group,
            fiscal_year=self.fy,
            period=self.period,
            prepared_by=self.prep,
            reviewed_by=self.rev,
            status="reviewed",
        )

        cert = ConsolidationCertification.objects.create(
            run=run
        )

        with self.assertRaises(ValueError):
            approve_consolidation(
                run,
                self.app,
            )

        certification_fields = [
            "trial_balance_agreed",
            "inter_entity_cleared",
            "bank_reconciliations_complete",
            "ap_ar_reconciled",
            "payroll_reconciled",
            "assets_reconciled",
            "debt_reconciled",
            "budget_actual_agreed",
        ]

        for field in certification_fields:
            setattr(cert, field, True)

        cert.save()

        approve_consolidation(
            run,
            self.app,
        )

        run.refresh_from_db()

        self.assertEqual(
            run.status,
            "approved",
        )