"""Module: tests.
"""
from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear, AccountingPeriod
from coa.models import Account, ChartOfAccountsVersion
from cash_planning.models import (
    CashPlan, CashPlanMonth, TreasuryCashForecast, CashWarrant,
    MonthlyRelease, ReleaseAllocation, TSAAllocationDecision,
)
from treasury.models import GovernmentBankAccount

class CashPlanningTest(TestCase):
    """CashPlanningTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("cpuser", "cp@test.gov.gm", "pass")
        self.org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        self.fy = FiscalYear.objects.create(
            name="2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            is_current=True, is_closed=False,
        )
        self.period = AccountingPeriod.objects.create(
            fiscal_year=self.fy, period_no=1, name="January",
            start_date=date(2026, 1, 1), end_date=date(2026, 1, 31), is_open=True,
        )
        self.version = ChartOfAccountsVersion.objects.create(
            code="COA-2026", name="COA 2026", effective_from="2026-01-01", status="active",
        )
        self.bank_acct = Account.objects.create(
            code="1101", name="TSB Main", account_type="asset",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.treasury_account = GovernmentBankAccount.objects.create(
            account_code="TSA-001", bank_name="Central Bank", account_name="TSB Main",
            account_number="12345678", currency="GMD", account_type="tsa",
            organization=self.org, current_balance=Decimal("1000000.00"),
            gl_account=self.bank_acct, is_primary_treasury_account=True,
            is_tsa_member=True, status="active",
        )

    def test_cash_plan_create(self):
        """Test: cash plan create."""
        plan = CashPlan.objects.create(
            reference="CP-2026-Q1", fiscal_year=self.fy, organization=self.org,
            quarter=1, planned_recurrent=Decimal("1000000.00"),
            planned_development=Decimal("500000.00"), planned_payroll=Decimal("2000000.00"),
            planned_debt_service=Decimal("300000.00"), planned_other=Decimal("200000.00"),
            total_required=Decimal("4000000.00"), status="draft", prepared_by=self.user,
        )
        self.assertEqual(plan.total_required, Decimal("4000000.00"))

    def test_cash_plan_total_must_equal_components(self):
        """Test: cash plan total must equal components."""
        with self.assertRaises(ValidationError):
            CashPlan.objects.create(
                reference="CP-2026-Q2", fiscal_year=self.fy, organization=self.org,
                quarter=2, planned_recurrent=Decimal("1000000.00"),
                planned_development=Decimal("500000.00"), planned_payroll=Decimal("2000000.00"),
                planned_debt_service=Decimal("300000.00"), planned_other=Decimal("200000.00"),
                total_required=Decimal("9000000.00"), status="draft", prepared_by=self.user,
            ).full_clean()

    def test_cash_plan_unique_per_org_quarter(self):
        """Test: cash plan unique per org quarter."""
        CashPlan.objects.create(
            reference="CP-2026-Q1-DUP", fiscal_year=self.fy, organization=self.org,
            quarter=1, total_required=Decimal("1000000.00"), status="draft",
            prepared_by=self.user,
        )
        with self.assertRaises(Exception):
            CashPlan.objects.create(
                reference="CP-2026-Q1-DUP2", fiscal_year=self.fy, organization=self.org,
                quarter=1, total_required=Decimal("2000000.00"), status="draft",
                prepared_by=self.user,
            ).full_clean()

    def test_cash_plan_month_create(self):
        """Test: cash plan month create."""
        plan = CashPlan.objects.create(
            reference="CP-2026-Q3", fiscal_year=self.fy, organization=self.org,
            quarter=3, total_required=Decimal("3000000.00"), status="draft",
            prepared_by=self.user,
        )
        month = CashPlanMonth.objects.create(
            cash_plan=plan, month_number=1, amount=Decimal("1000000.00"),
            notes="January",
        )
        self.assertEqual(month.amount, Decimal("1000000.00"))

    def test_treasury_cash_forecast_create(self):
        """Test: treasury cash forecast create."""
        forecast = TreasuryCashForecast.objects.create(
            reference="TCF-2026-0001", fiscal_year=self.fy, period=self.period,
            opening_cash=Decimal("1000000.00"), expected_revenue=Decimal("2000000.00"),
            expected_grants=Decimal("500000.00"), payroll_outflows=Decimal("1000000.00"),
            procurement_outflows=Decimal("500000.00"), closing_cash=Decimal("2000000.00"),
            minimum_cash_buffer=Decimal("500000.00"), status="draft",
            prepared_by=self.user,
        )
        self.assertEqual(forecast.projected_inflows, Decimal("2500000.00"))
        self.assertEqual(forecast.projected_outflows, Decimal("1500000.00"))
        self.assertEqual(forecast.liquidity_gap, Decimal("1500000.00"))

    def test_treasury_cash_forecast_closing_must_match_formula(self):
        """Test: treasury cash forecast closing must match formula."""
        with self.assertRaises(ValidationError):
            TreasuryCashForecast.objects.create(
                reference="TCF-2026-0002", fiscal_year=self.fy, period=self.period,
                opening_cash=Decimal("1000000.00"), expected_revenue=Decimal("2000000.00"),
                expected_grants=Decimal("0.00"), payroll_outflows=Decimal("500000.00"),
                procurement_outflows=Decimal("0.00"), closing_cash=Decimal("5000000.00"),
                status="draft", prepared_by=self.user,
            ).full_clean()

    def test_cash_warrant_create(self):
        """Test: cash warrant create."""
        plan = CashPlan.objects.create(
            reference="CP-2026-Q4", fiscal_year=self.fy, organization=self.org,
            quarter=4, total_required=Decimal("5000000.00"), status="approved",
            prepared_by=self.user,
        )
        warrant = CashWarrant.objects.create(
            reference="CW-2026-0001", fiscal_year=self.fy, organization=self.org,
            quarter=4, cash_plan=plan, amount_requested=Decimal("2000000.00"),
            amount_approved=Decimal("1500000.00"), purpose="Q4 operations",
            status="draft", requested_by=self.user,
        )
        self.assertEqual(warrant.unreleased_balance, Decimal("1500000.00"))

    def test_cash_warrant_request_exceeds_plan_rejected(self):
        """Test: cash warrant request exceeds plan rejected."""
        plan = CashPlan.objects.create(
            reference="CP-2026-Q4-DUP", fiscal_year=self.fy, organization=self.org,
            quarter=4, total_required=Decimal("1000000.00"), status="approved",
            prepared_by=self.user,
        )
        with self.assertRaises(ValidationError):
            CashWarrant(
                reference="CW-2026-0002", fiscal_year=self.fy, organization=self.org,
                quarter=4, cash_plan=plan, amount_requested=Decimal("5000000.00"),
                purpose="Too much", requested_by=self.user,
            ).full_clean()

    def test_monthly_release_create(self):
        """Test: monthly release create."""
        plan = CashPlan.objects.create(
            reference="CP-2026-Q4-2", fiscal_year=self.fy, organization=self.org,
            quarter=4, total_required=Decimal("5000000.00"), status="approved",
            prepared_by=self.user,
        )
        warrant = CashWarrant.objects.create(
            reference="CW-2026-0003", fiscal_year=self.fy, organization=self.org,
            quarter=4, cash_plan=plan, amount_requested=Decimal("2000000.00"),
            amount_approved=Decimal("2000000.00", ), purpose="Q4", status="approved",
            requested_by=self.user,
        )
        release = MonthlyRelease.objects.create(
            reference="MR-2026-0001", warrant=warrant, month_number=1,
            amount=Decimal("500000.00"), status="draft",
        )
        self.assertEqual(release.amount, Decimal("500000.00"))

    def test_monthly_release_exceeds_unreleased_balance_rejected(self):
        """Test: monthly release exceeds unreleased balance rejected."""
        plan = CashPlan.objects.create(
            reference="CP-2026-Q4-3", fiscal_year=self.fy, organization=self.org,
            quarter=4, total_required=Decimal("5000000.00"), status="approved",
            prepared_by=self.user,
        )
        warrant = CashWarrant.objects.create(
            reference="CW-2026-0004", fiscal_year=self.fy, organization=self.org,
            quarter=4, cash_plan=plan, amount_requested=Decimal("1000000.00"),
            amount_approved=Decimal("1000000.00"), purpose="Q4", status="approved",
            requested_by=self.user,
        )
        with self.assertRaises(ValidationError):
            MonthlyRelease(
                reference="MR-2026-0002", warrant=warrant, month_number=1,
                amount=Decimal("2000000.00"), status="draft",
            ).full_clean()

    def test_release_allocation_create(self):
        """Test: release allocation create."""
        plan = CashPlan.objects.create(
            reference="CP-2026-Q4-4", fiscal_year=self.fy, organization=self.org,
            quarter=4, total_required=Decimal("5000000.00"), status="approved",
            prepared_by=self.user,
        )
        warrant = CashWarrant.objects.create(
            reference="CW-2026-0005", fiscal_year=self.fy, organization=self.org,
            quarter=4, cash_plan=plan, amount_requested=Decimal("1000000.00"),
            amount_approved=Decimal("1000000.00"), purpose="Q4", status="approved",
            requested_by=self.user,
        )
        release = MonthlyRelease.objects.create(
            reference="MR-2026-0003", warrant=warrant, month_number=1,
            amount=Decimal("500000.00"), status="draft",
        )
        from budget.models import BudgetVersion, BudgetLine
        bv = BudgetVersion.objects.create(
            name="CBMS 2026", fiscal_year=self.fy, version_type="approved",
            status="approved", created_by=self.user,
        )
        bline = BudgetLine.objects.create(
            version=bv, organization=self.org,
            account=Account.objects.create(
                code="6101", name="G&S", account_type="expense",
                posting_allowed=True, active=True, coa_version=self.version,
            ), approved_amount=Decimal("1000000.00"),
        )
        alloc = ReleaseAllocation.objects.create(
            monthly_release=release, budget_line=bline,
            amount=Decimal("300000.00"), amount_committed=Decimal("100000.00"),
            amount_spent=Decimal("50000.00"),
        )
        self.assertEqual(alloc.available_for_commitment, Decimal("150000.00"))

    def test_tsa_allocation_decision_create(self):
        """Test: tsa allocation decision create."""
        from treasury.services import calculate_daily_treasury_position
        forecast = TreasuryCashForecast.objects.create(
            reference="TCF-2026-0003", fiscal_year=self.fy, period=self.period,
            opening_cash=Decimal("1000000.00"), expected_revenue=Decimal("2000000.00"),
            payroll_outflows=Decimal("500000.00"), procurement_outflows=Decimal("0.00"),
            closing_cash=Decimal("2500000.00"), minimum_cash_buffer=Decimal("500000.00"),
            status="draft", prepared_by=self.user,
        )
        decision = TSAAllocationDecision.objects.create(
            reference="TSA-2026-0001", forecast=forecast,
            decision_date=date(2026, 2, 1), available_cash=Decimal("2500000.00"),
            protected_payroll=Decimal("500000.00"), protected_debt_service=Decimal("0.00"),
            discretionary_cash=Decimal("2000000.00"), status="draft",
            prepared_by=self.user,
        )
        self.assertEqual(decision.available_cash, Decimal("2500000.00"))

    def test_tsa_allocation_exceeds_available_rejected(self):
        """Test: tsa allocation exceeds available rejected."""
        forecast = TreasuryCashForecast.objects.create(
            reference="TCF-2026-0004", fiscal_year=self.fy, period=self.period,
            opening_cash=Decimal("1000000.00"), expected_revenue=Decimal("1000000.00"),
            payroll_outflows=Decimal("0.00"), procurement_outflows=Decimal("0.00"),
            closing_cash=Decimal("1000000.00"), minimum_cash_buffer=Decimal("100000.00"),
            status="draft", prepared_by=self.user,
        )
        with self.assertRaises(ValidationError):
            TSAAllocationDecision(
                reference="TSA-2026-0002", forecast=forecast,
                decision_date=date(2026, 2, 1), available_cash=Decimal("1000000.00"),
                protected_payroll=Decimal("600000.00"),
                protected_debt_service=Decimal("500000.00"),
                discretionary_cash=Decimal("500000.00"), status="draft",
                prepared_by=self.user,
            ).full_clean()
