"""Module: tests.
"""
from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date
from django.contrib.auth.models import Group
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear
from coa.models import Account, ChartOfAccountsVersion
from budget.models import (
    BudgetVersion, Programme, BudgetCeiling, BudgetLine, BudgetSubmission,
    Appropriation, BudgetRelease, VirementRequest, SupplementaryBudget,
    WarrantRelease, BudgetActual,
)


class BudgetTest(TestCase):
    """BudgetTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("budgetuser", "budget@test.gov.gm", "pass")
        self.org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        self.fy = FiscalYear.objects.create(
            name="2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            is_current=True, is_closed=False,
        )
        self.version = ChartOfAccountsVersion.objects.create(
            code="COA-2026", name="COA 2026", effective_from="2026-01-01", status="active",
        )
        self.expense_acct = Account.objects.create(
            code="6101", name="Goods and Services", account_type="expense",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.budget_ver = BudgetVersion.objects.create(
            name="CBMS 2026 Approved", fiscal_year=self.fy, version_type="approved",
            status="approved", created_by=self.user,
        )
        self.programme = Programme.objects.create(
            code="P001", name="General Administration", organization=self.org, active=True,
        )

    def test_budget_version_create(self):
        """Test: budget version create."""
        self.assertEqual(self.budget_ver.status, "approved")
        self.assertEqual(self.budget_ver.fiscal_year, self.fy)

    def test_programme_create(self):
        """Test: programme create."""
        self.assertEqual(self.programme.organization, self.org)
        self.assertTrue(self.programme.active)

    def test_budget_ceiling_create(self):
        """Test: budget ceiling create."""
        ceiling = BudgetCeiling.objects.create(
            fiscal_year=self.fy, organization=self.org, account=self.expense_acct,
            programme=self.programme, amount=Decimal("1000000.00"), active=True,
        )
        self.assertEqual(ceiling.amount, Decimal("1000000.00"))

    def test_budget_ceiling_negative_rejected(self):
        """Test: budget ceiling negative rejected."""
        with self.assertRaises(ValidationError):
            ceiling = BudgetCeiling(
                fiscal_year=self.fy, organization=self.org, account=self.expense_acct,
                amount=Decimal("-100.00"), active=True,
            )
            ceiling.full_clean()

    def test_budget_line_create(self):
        """Test: budget line create."""
        line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            programme=self.programme, approved_amount=Decimal("500000.00"),
        )
        self.assertEqual(line.approved_amount, Decimal("500000.00"))
        self.assertEqual(line.revised_budget, Decimal("500000.00"))

    def test_budget_line_available_budget(self):
        """Test: budget line available budget."""
        line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("500000.00"), committed_amount=Decimal("100000.00"),
            actual_amount=Decimal("50000.00"),
        )
        self.assertEqual(line.available_budget, Decimal("350000.00"))

    def test_budget_line_expense_account_only(self):
        """Test: budget line expense account only."""
        revenue_acct = Account.objects.create(
            code="4101", name="Tax Revenue", account_type="revenue",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        with self.assertRaises(ValidationError):
            line = BudgetLine(
                version=self.budget_ver, organization=self.org, account=revenue_acct,
                approved_amount=Decimal("1000.00"),
            )
            line.full_clean()

    def test_budget_submission_create(self):
        """Test: budget submission create."""
        sub = BudgetSubmission.objects.create(
            version=self.budget_ver, organization=self.org, status="draft",
            justification="Annual budget", submitted_by=self.user,
        )
        self.assertIsNotNone(sub.reference)
        self.assertTrue(sub.reference.startswith("SUB-2026-"))

    def test_appropriation_create(self):
        """Test: appropriation create."""
        app = Appropriation.objects.create(
            version=self.budget_ver, organization=self.org, amount=Decimal("500000.00"),
            appropriation_date=date(2026, 1, 1), status="draft", created_by=self.user,
        )
        self.assertIsNotNone(app.reference)
        self.assertTrue(app.reference.startswith("APP-2026-"))

    def test_budget_release_create(self):
        """Test: budget release create."""
        from ledger.models import AccountingPeriod
        period1 = AccountingPeriod.objects.create(
            fiscal_year=self.fy, period_no=1, name="January",
            start_date=date(2026, 1, 1), end_date=date(2026, 1, 31), is_open=True,
        )
        period2 = AccountingPeriod.objects.create(
            fiscal_year=self.fy, period_no=3, name="March",
            start_date=date(2026, 3, 1), end_date=date(2026, 3, 31), is_open=True,
        )
        release = BudgetRelease.objects.create(
            fiscal_year=self.fy, organization=self.org, release_date=date(2026, 3, 1),
            period_from=period1, period_to=period2, amount=Decimal("200000.00"),
            status="draft", created_by=self.user,
        )
        self.assertIsNotNone(release.reference)
        self.assertTrue(release.reference.startswith("REL-2026-"))

    def test_budget_release_periods_same_year(self):
        """Test: budget release periods same year."""
        from ledger.models import AccountingPeriod
        period1 = AccountingPeriod.objects.create(
            fiscal_year=self.fy, period_no=1, name="January",
            start_date=date(2026, 1, 1), end_date=date(2026, 1, 31), is_open=True,
        )
        period2 = AccountingPeriod.objects.create(
            fiscal_year=self.fy, period_no=2, name="February",
            start_date=date(2026, 2, 1), end_date=date(2026, 2, 28), is_open=True,
        )
        release = BudgetRelease(
            fiscal_year=self.fy, organization=self.org, release_date=date(2026, 2, 1),
            period_from=period2, period_to=period1, amount=Decimal("100000.00"),
            status="draft", created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            release.full_clean()

    def test_virement_request_create(self):
        """Test: virement request create."""
        line1 = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("500000.00"),
        )
        line2 = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("300000.00"),
        )
        vir = VirementRequest.objects.create(
            fiscal_year=self.fy, organization=self.org, source_line=line1,
            destination_line=line2, amount=Decimal("50000.00"), reason="Reallocation",
            requested_by=self.user,
        )
        self.assertIsNotNone(vir.reference)
        self.assertTrue(vir.reference.startswith("VIR-2026-"))

    def test_virement_exceeds_available_budget_rejected(self):
        """Test: virement exceeds available budget rejected."""
        line1 = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("100000.00"),
        )
        line2 = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("300000.00"),
        )
        vir = VirementRequest(
            fiscal_year=self.fy, organization=self.org, source_line=line1,
            destination_line=line2, amount=Decimal("200000.00"), reason="Too much",
            requested_by=self.user,
        )
        with self.assertRaises(ValidationError):
            vir.full_clean()

    def test_supplementary_budget_create(self):
        """Test: supplementary budget create."""
        line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("500000.00"),
        )
        sup = SupplementaryBudget.objects.create(
            fiscal_year=self.fy, organization=self.org, budget_line=line,
            amount=Decimal("100000.00"), reason="Additional funding",
            requested_by=self.user,
        )
        self.assertIsNotNone(sup.reference)
        self.assertTrue(sup.reference.startswith("SUP-2026-"))

    def test_warrant_release_create(self):
        """Test: warrant release create."""
        line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("500000.00"),
        )
        wr = WarrantRelease.objects.create(
            reference="WR-2026-0001", fiscal_year=self.fy, organization=self.org,
            budget_line=line, month="January", release_date=date(2026, 1, 31),
            amount=Decimal("100000.00"), funds_available=Decimal("400000.00"),
        )
        self.assertEqual(wr.amount, Decimal("100000.00"))

    def test_budget_actual_create(self):
        """Test: budget actual create."""
        line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("500000.00"),
        )
        actual = BudgetActual.objects.create(
            fiscal_year=self.fy, organization=self.org, budget_line=line,
            account=self.expense_acct, period_month=1, transaction_type="GEXP",
            amount=Decimal("25000.00"),
        )
        self.assertEqual(actual.amount, Decimal("25000.00"))
