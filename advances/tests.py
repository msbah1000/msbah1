"""Module: tests.
"""
from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date, timedelta
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear
from coa.models import Account, ChartOfAccountsVersion
from budget.models import BudgetVersion, BudgetLine
from advances.models import (
    AdvanceType, StaffAdvance, AdvanceRetirement, PettyCashFund,
    PettyCashTransaction, StaffClaim,
)


class AdvancesTest(TestCase):
    """AdvancesTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("advuser", "adv@test.gov.gm", "pass")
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
        self.line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("2000000.00"),
        )

    def test_advance_type_create(self):
        """Test: advance type create."""
        at = AdvanceType.objects.create(
            code="IMP", name="Imprest", default_retirement_days=14,
            requires_supporting_documents=True, active=True,
        )
        self.assertEqual(at.code, "IMP")

    def test_advance_type_code_unique(self):
        """Test: advance type code unique."""
        AdvanceType.objects.create(
            code="IMP", name="Imprest", default_retirement_days=14, active=True,
        )
        with self.assertRaises(Exception):
            AdvanceType.objects.create(
                code="IMP", name="Dup", active=True,
            )

    def test_staff_advance_create(self):
        """Test: staff advance create."""
        at = AdvanceType.objects.create(
            code="TRAVEL", name="Travel Advance", default_retirement_days=14,
            active=True,
        )
        advance = StaffAdvance.objects.create(
            reference="ADV-2026-0001", advance_type=at,
            employee_name="John Doe", employee_number="EMP-001",
            organization=self.org, fiscal_year=self.fy,
            request_date=date(2026, 2, 1), purpose="Travel to region",
            amount_requested=Decimal("50000.00"),
            budget_line=self.line, requested_by=self.user,
        )
        self.assertEqual(advance.reference, "ADV-2026-0001")
        self.assertEqual(advance.outstanding_balance, Decimal("0.00"))

    def test_advance_amount_must_be_positive(self):
        """Test: advance amount must be positive."""
        at = AdvanceType.objects.create(
            code="TRAVEL2", name="Travel Advance 2", active=True,
        )
        with self.assertRaises(ValidationError):
            StaffAdvance(
                reference="ADV-2026-0002", advance_type=at,
                employee_name="Bad", organization=self.org, fiscal_year=self.fy,
                request_date=date(2026, 2, 1), purpose="Test",
                amount_requested=Decimal("-100.00"),
                budget_line=self.line, requested_by=self.user,
            ).full_clean()

    def test_advance_budget_line_wrong_org_rejected(self):
        """Test: advance budget line wrong org rejected."""
        at = AdvanceType.objects.create(code="TRAVEL3", name="Travel 3", active=True)
        other_org = OrganizationUnit.objects.create(
            code="BE06", name="Ministry Six", unit_type="ministry", be_code="06",
        )
        other_line = BudgetLine.objects.create(
            version=self.budget_ver, organization=other_org, account=Account.objects.create(
                code="6103", name="G&S Other", account_type="expense",
                posting_allowed=True, active=True, coa_version=self.version,
            ), approved_amount=Decimal("1000.00"),
        )
        with self.assertRaises(ValidationError):
            StaffAdvance(
                reference="ADV-2026-0003", advance_type=at,
                employee_name="Bad Org", organization=self.org, fiscal_year=self.fy,
                request_date=date(2026, 2, 1), purpose="Test",
                amount_requested=Decimal("1000.00"),
                budget_line=other_line, requested_by=self.user,
            ).full_clean()

    def test_staff_advance_outstanding_balance(self):
        """Test: staff advance outstanding balance."""
        at = AdvanceType.objects.create(code="TRAVEL4", name="Travel 4", active=True)
        advance = StaffAdvance.objects.create(
            reference="ADV-2026-0004", advance_type=at,
            employee_name="John", organization=self.org, fiscal_year=self.fy,
            request_date=date(2026, 2, 1), purpose="Test",
            amount_requested=Decimal("50000.00"), amount_paid=Decimal("50000.00"),
            amount_retired=Decimal("20000.00"), budget_line=self.line,
            requested_by=self.user,
        )
        self.assertEqual(advance.outstanding_balance, Decimal("30000.00"))

    def test_advance_retirement_create(self):
        """Test: advance retirement create."""
        at = AdvanceType.objects.create(code="TRAVEL5", name="Travel 5", active=True)
        advance = StaffAdvance.objects.create(
            reference="ADV-2026-0005", advance_type=at,
            employee_name="John", organization=self.org, fiscal_year=self.fy,
            request_date=date(2026, 2, 1), purpose="Test",
            amount_requested=Decimal("50000.00"), amount_paid=Decimal("50000.00"),
            budget_line=self.line, requested_by=self.user,
        )
        ret = AdvanceRetirement.objects.create(
            reference="RET-2026-0001", advance=advance,
            retirement_date=date(2026, 3, 1), amount_accounted_for=Decimal("30000.00"),
            cash_refund=Decimal("10000.00"), prepared_by=self.user,
        )
        self.assertEqual(ret.total_retired_value, Decimal("40000.00"))

    def test_advance_retirement_exceeds_outstanding_rejected(self):
        """Test: advance retirement exceeds outstanding rejected."""
        at = AdvanceType.objects.create(code="TRAVEL6", name="Travel 6", active=True)
        advance = StaffAdvance.objects.create(
            reference="ADV-2026-0006", advance_type=at,
            employee_name="John", organization=self.org, fiscal_year=self.fy,
            request_date=date(2026, 2, 1), purpose="Test",
            amount_requested=Decimal("50000.00"), amount_paid=Decimal("50000.00"),
            budget_line=self.line, requested_by=self.user,
        )
        with self.assertRaises(ValidationError):
            AdvanceRetirement(
                reference="RET-2026-0002", advance=advance,
                retirement_date=date(2026, 3, 1), amount_accounted_for=Decimal("60000.00"),
                prepared_by=self.user,
            ).full_clean()

    def test_petty_cash_fund_create(self):
        """Test: petty cash fund create."""
        fund = PettyCashFund.objects.create(
            code="PC-001", name="Office Petty Cash", organization=self.org,
            custodian_name="Clerk", authorized_float=Decimal("50000.00"),
            current_balance=Decimal("50000.00"), active=True,
        )
        self.assertEqual(fund.code, "PC-001")

    def test_petty_cash_float_must_be_positive(self):
        """Test: petty cash float must be positive."""
        with self.assertRaises(ValidationError):
            PettyCashFund(
                code="PC-002", name="Bad Fund", organization=self.org,
                custodian_name="Clerk", authorized_float=Decimal("0.00"),
            ).full_clean()

    def test_petty_cash_expense_insufficient_balance_rejected(self):
        """Test: petty cash expense insufficient balance rejected."""
        fund = PettyCashFund.objects.create(
            code="PC-003", name="Low Fund", organization=self.org,
            custodian_name="Clerk", authorized_float=Decimal("10000.00"),
            current_balance=Decimal("5000.00"), active=True,
        )
        acct = Account.objects.create(
            code="6102", name="G&S", account_type="expense",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        with self.assertRaises(ValidationError):
            PettyCashTransaction(
                reference="PCT-001", fund=fund,
                transaction_date=date(2026, 2, 1), transaction_type="expense",
                description="Bad", amount=Decimal("10000.00"),
                expense_account=acct, processed_by=self.user,
            ).full_clean()

    def test_staff_claim_create(self):
        """Test: staff claim create."""
        claim = StaffClaim.objects.create(
            reference="CLM-2026-0001", employee_name="Jane Doe",
            organization=self.org, claim_date=date(2026, 2, 1),
            description="Overnight allowance", amount=Decimal("5000.00"),
            budget_line=self.line, submitted_by=self.user,
        )
        self.assertEqual(claim.amount, Decimal("5000.00"))

    def test_staff_claim_amount_must_be_positive(self):
        """Test: staff claim amount must be positive."""
        with self.assertRaises(ValidationError):
            StaffClaim(
                reference="CLM-2026-0002", employee_name="Bad",
                organization=self.org, claim_date=date(2026, 2, 1),
                description="Bad", amount=Decimal("-100.00"),
                budget_line=self.line, submitted_by=self.user,
            ).full_clean()
