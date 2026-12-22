"""Module: tests.
"""
from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal
from django.utils import timezone
from datetime import date
from ledger.models import FiscalYear, AccountingPeriod, PostingConfiguration, JournalEntry, JournalLine, LedgerCloseChecklist
from organizations.models import OrganizationUnit
from coa.models import Account, ChartOfAccountsVersion


class LedgerTest(TestCase):
    """LedgerTest."""
    def setUp(self):
        """setUp."""
        self.org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        # Finance (BE 01) is the parent ministry; AGD is a sub-department under it
        self.finance = OrganizationUnit.objects.create(
            code="12", name="Ministry of Finance", unit_type="ministry", be_code="01",
        )
        self.agd = OrganizationUnit.objects.create(
            code="120303", name="Accountant General's Department", unit_type="department",
            parent=self.finance,
        )
        # BE 00 = Central Payment Centre (Treasury), separate from AGD
        self.be00 = OrganizationUnit.objects.create(
            code="BE00", name="Treasury - Central Payment Processing", unit_type="department",
            be_code="00", is_payment_centre=True,
        )
        self.version = ChartOfAccountsVersion.objects.create(
            code="COA-2026", name="COA 2026", effective_from="2026-01-01", status="active",
        )
        self.expense_acct = Account.objects.create(
            code="6101", name="Goods and Services", account_type="expense",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.liability_acct = Account.objects.create(
            code="2101", name="Accounts Payable", account_type="liability",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.bank_acct = Account.objects.create(
            code="1101", name="TSB Main", account_type="asset",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.fy = FiscalYear.objects.create(
            name="2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            is_current=True, is_closed=False,
        )
        self.period = AccountingPeriod.objects.create(
            fiscal_year=self.fy, period_no=1, name="January 2026",
            start_date=date(2026, 1, 1), end_date=date(2026, 1, 31), is_open=True,
        )

    def test_fiscal_year_create(self):
        """Test: fiscal year create."""
        self.assertEqual(self.fy.name, "2026")
        self.assertTrue(self.fy.is_current)
        self.assertFalse(self.fy.is_closed)

    def test_accounting_period_create(self):
        """Test: accounting period create."""
        self.assertEqual(self.period.period_no, 1)
        self.assertTrue(self.period.is_open)

    def test_period_cannot_overlap_same_year(self):
        """Test: period cannot overlap same year."""
        with self.assertRaises(Exception):
            AccountingPeriod.objects.create(
                fiscal_year=self.fy, period_no=1, name="Jan Dup",
                start_date=date(2026, 1, 15), end_date=date(2026, 2, 15), is_open=True,
            )

    def test_posting_configuration_create(self):
        """Test: posting configuration create."""
        cfg = PostingConfiguration.objects.create(
            organization=self.org,
            accounts_payable_account=self.liability_acct,
            accounts_receivable_account=self.expense_acct,
            default_bank_account=self.bank_acct,
            default_expense_account=self.expense_acct,
            default_liability_account=self.liability_acct,
            active=True,
        )
        self.assertEqual(cfg.organization, self.org)
        self.assertEqual(cfg.default_expense_account.code, "6101")

    def test_posting_configuration_government_default(self):
        """Test: posting configuration government default."""
        cfg = PostingConfiguration.objects.create(
            organization=None,
            accounts_payable_account=self.liability_acct,
            accounts_receivable_account=self.expense_acct,
            default_bank_account=self.bank_acct,
            default_expense_account=self.expense_acct,
            default_liability_account=self.liability_acct,
            active=True,
        )
        self.assertIsNone(cfg.organization)

    def test_journal_entry_create_and_balance(self):
        """Test: journal entry create and balance."""
        from django.conf import settings
        user = None  # Will be set by test
        from accounts.models import User
        user = User.objects.create_superuser("testuser", "test@test.gov.gm", "pass")
        journal = JournalEntry.objects.create(
            reference="JV-2026-0000001", date=date(2026, 1, 15), period=self.period,
            description="Test journal", organization=self.org, status="draft",
            source_module="ledger", source_reference="TEST-001",
            created_by=user, approved_by=user,
        )
        JournalLine.objects.create(
            journal=journal, account=self.expense_acct,
            description="Expense line", debit=Decimal("1000.00"), credit=Decimal("0"),
        )
        JournalLine.objects.create(
            journal=journal, account=self.bank_acct,
            description="Bank line", debit=Decimal("0"), credit=Decimal("1000.00"),
        )
        self.assertTrue(journal.is_balanced)
        self.assertEqual(journal.total_debit, Decimal("1000.00"))
        self.assertEqual(journal.total_credit, Decimal("1000.00"))

    def test_journal_line_cannot_have_both_debit_and_credit(self):
        """Test: journal line cannot have both debit and credit."""
        from accounts.models import User
        user = User.objects.create_superuser("testuser2", "test2@test.gov.gm", "pass")
        journal = JournalEntry.objects.create(
            reference="JV-2026-0000002", date=date(2026, 1, 15), period=self.period,
            description="Test journal", organization=self.org, status="draft",
            source_module="ledger", source_reference="TEST-002",
            created_by=user,
        )
        line = JournalLine(
            journal=journal, account=self.expense_acct,
            description="Bad line", debit=Decimal("100"), credit=Decimal("50"),
        )
        with self.assertRaises(ValidationError):
            line.full_clean()

    def test_posted_journal_immutable(self):
        """Test: posted journal immutable."""
        from accounts.models import User
        user = User.objects.create_superuser("testuser3", "test3@test.gov.gm", "pass")
        journal = JournalEntry.objects.create(
            reference="JV-2026-0000003", date=date(2026, 1, 15), period=self.period,
            description="Posted journal", organization=self.org, status="posted",
            source_module="ledger", source_reference="TEST-003",
            created_by=user, posted_at=timezone.now(),
        )
        journal.status = "draft"
        with self.assertRaises(ValidationError):
            journal.save()

    def test_ledger_close_checklist(self):
        """Test: ledger close checklist."""
        from accounts.models import User
        user = User.objects.create_superuser("testuser4", "test4@test.gov.gm", "pass")
        checklist = LedgerCloseChecklist.objects.create(
            period=self.period, reviewed_by=user,
            bank_reconciled=True, ap_reconciled=True, ar_reconciled=True,
            payroll_posted=True, revenue_reconciled=True, suspense_cleared=True,
        )
        self.assertTrue(checklist.ready_to_close)

    def test_close_checklist_not_ready(self):
        """Test: close checklist not ready."""
        from accounts.models import User
        user = User.objects.create_superuser("testuser5", "test5@test.gov.gm", "pass")
        checklist = LedgerCloseChecklist.objects.create(
            period=self.period, reviewed_by=user,
            bank_reconciled=False, ap_reconciled=True, ar_reconciled=True,
            payroll_posted=True, revenue_reconciled=True, suspense_cleared=True,
        )
        self.assertFalse(checklist.ready_to_close)
