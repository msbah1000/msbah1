"""Module: tests.
"""
from django.test import TestCase
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date
from django.utils import timezone
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear, AccountingPeriod, PostingConfiguration
from coa.models import Account, ChartOfAccountsVersion
from treasury.models import (
    GovernmentBankAccount, PaymentBatch, PaymentBatchItem, BankStatement,
    BankStatementLine, BankReconciliation, TreasuryCashForecast,
    TreasuryTransfer, PaymentSchedule, ReconciliationException,
)
from treasury.services import (
    require_agd, recalc_batch_total, validate_batch, submit_batch, approve_batch,
    release_batch, complete_payment_item, submit_transfer, approve_transfer,
    execute_transfer, calculate_daily_treasury_position,
)
from payables.models import SupplierInvoice, PaymentVoucher
from procurement.models import Supplier, PurchaseRequisition, PurchaseRequisitionItem, PurchaseOrder
from payables.services import (
    submit_invoice, approve_invoice, create_payment_voucher, submit_voucher,
    mda_approve_1, mda_approve_2, agd_approve_1, agd_approve_2,
)
from commitments.services import submit_commitment, approve_commitment
from procurement.services import submit_requisition, approve_requisition, create_po_from_requisition


class TreasuryTest(TestCase):
    """TreasuryTest."""
    def setUp(self):
        """setUp."""
        self.preparer = User.objects.create_user("prep", "prep@test.gov.gm", "pass")
        self.approver = User.objects.create_user("appr", "appr@test.gov.gm", "pass")
        self.admin = User.objects.create_superuser("admin", "admin@test.gov.gm", "pass")
        self.agd_user = User.objects.create_user("agd1", "agd1@test.gov.gm", "pass")
        self.agd_user2 = User.objects.create_user("agd2", "agd2@test.gov.gm", "pass")
        self.org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        # Finance (BE 01) is the parent ministry; AGD is a sub-department under it
        self.finance = OrganizationUnit.objects.create(
            code="12", name="Ministry of Finance", unit_type="ministry", be_code="01",
        )
        self.preparer.organization = self.org
        self.preparer.save()
        self.approver.organization = self.org
        self.approver.save()
        self.agd = OrganizationUnit.objects.create(
            code="120303", name="Accountant General's Department", unit_type="department",
            parent=self.finance,
        )
        self.agd_user.organization = self.agd
        self.agd_user.save()
        self.agd_user2.organization = self.agd
        self.agd_user2.save()
        self.g1 = Group.objects.create(name="MDA Voucher Approver 1")
        self.g2 = Group.objects.create(name="MDA Voucher Approver 2")
        self.g3 = Group.objects.create(name="AGD Voucher Approver 1")
        self.g4 = Group.objects.create(name="AGD Voucher Approver 2")
        self.g5 = Group.objects.create(name="AGD Payment Officer")
        self.agd_user.groups.add(self.g3)
        self.agd_user.groups.add(self.g4)
        self.agd_user2.groups.add(self.g3)
        self.agd_user2.groups.add(self.g4)
        self.fy = FiscalYear.objects.create(
            name="2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            is_current=True, is_closed=False,
        )
        self.period = AccountingPeriod.objects.create(
            fiscal_year=self.fy, period_no=1, name="January",
            start_date=date(2026, 1, 1), end_date=date(2026, 1, 31), is_open=True,
        )
        AccountingPeriod.objects.create(
            fiscal_year=self.fy, period_no=2, name="February",
            start_date=date(2026, 2, 1), end_date=date(2026, 2, 28), is_open=True,
        )
        self.version = ChartOfAccountsVersion.objects.create(
            code="COA-2026", name="COA 2026", effective_from="2026-01-01", status="active",
        )
        self.bank_gl_acct = Account.objects.create(
            code="1101", name="TSB Main", account_type="asset",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.treasury_ap_acct = Account.objects.create(
            code="2202", name="Accounts Payable", account_type="liability",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.treasury_ar_acct = Account.objects.create(
            code="2302", name="Accounts Receivable", account_type="asset",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        PostingConfiguration.objects.create(
            organization=self.org,
            accounts_payable_account=self.treasury_ap_acct,
            accounts_receivable_account=self.treasury_ar_acct,
            default_bank_account=self.bank_gl_acct,
            active=True,
        )
        PostingConfiguration.objects.create(
            organization=None,
            accounts_payable_account=self.treasury_ap_acct,
            accounts_receivable_account=self.treasury_ar_acct,
            default_bank_account=self.bank_gl_acct,
            active=True,
        )
        self.treasury_account = GovernmentBankAccount.objects.create(
            account_code="TSA-001", bank_name="Central Bank", account_name="TSB Main",
            account_number="12345678", currency="GMD", account_type="tsa",
            organization=self.agd, current_balance=Decimal("1000000.00"),
            gl_account=self.bank_gl_acct, is_primary_treasury_account=True,
            is_tsa_member=True, status="active",
        )

    def test_require_agd_non_agd_raises(self):
        """Test: require agd non agd raises."""
        with self.assertRaises(PermissionError):
            require_agd(self.preparer)

    def test_require_agd_passes(self):
        """Test: require agd passes."""
        self.assertIsNone(require_agd(self.agd_user))

    def test_bank_account_create(self):
        """Test: bank account create."""
        self.assertEqual(self.treasury_account.account_code, "TSA-001")
        self.assertEqual(self.treasury_account.current_balance, Decimal("1000000.00"))

    def test_bank_account_primary_must_be_tsa(self):
        """Test: bank account primary must be tsa."""
        with self.assertRaises(ValidationError):
            acct = GovernmentBankAccount(
                account_code="TSA-002", bank_name="Commercial Bank",
                account_name="Operational", account_number="87654321",
                account_type="operational", organization=self.org,
                is_primary_treasury_account=True,
            )
            acct.full_clean()

    def test_payment_batch_create(self):
        """Test: payment batch create."""
        batch = PaymentBatch.objects.create(
            reference="TB-2026-0001", bank_account=self.treasury_account,
            batch_date=date(2026, 2, 1), description="Test batch",
            total_amount=Decimal("0.00"), status="draft", prepared_by=self.preparer,
        )
        self.assertEqual(batch.status, "draft")

    def test_recalc_batch_total(self):
        """Test: recalc batch total."""
        batch = PaymentBatch.objects.create(
            reference="TB-2026-0002", bank_account=self.treasury_account,
            batch_date=date(2026, 2, 1), description="Test batch",
            total_amount=Decimal("0.00"), status="draft", prepared_by=self.preparer,
        )
        total = recalc_batch_total(batch)
        self.assertEqual(total, Decimal("0.00"))

    def test_validate_batch_empty_rejected(self):
        """Test: validate batch empty rejected."""
        batch = PaymentBatch.objects.create(
            reference="TB-2026-0003", bank_account=self.treasury_account,
            batch_date=date(2026, 2, 1), description="Empty batch",
            total_amount=Decimal("0.00"), status="draft", prepared_by=self.preparer,
        )
        with self.assertRaises(ValueError):
            validate_batch(batch)

    def test_submit_batch_requires_agd(self):
        """Test: submit batch requires agd."""
        batch = PaymentBatch.objects.create(
            reference="TB-2026-0004", bank_account=self.treasury_account,
            batch_date=date(2026, 2, 1), description="Test batch",
            total_amount=Decimal("0.00"), status="draft", prepared_by=self.preparer,
        )
        with self.assertRaises(PermissionError):
            submit_batch(batch, self.preparer)

    def test_approve_batch_enforces_sod(self):
        """Test: approve batch enforces sod."""
        batch = PaymentBatch.objects.create(
            reference="TB-2026-0005", bank_account=self.treasury_account,
            batch_date=date(2026, 2, 1), description="Test batch",
            total_amount=Decimal("0.00"), status="draft", prepared_by=self.preparer,
        )
        with self.assertRaises(PermissionError):
            approve_batch(batch, self.preparer)  # preparer cannot approve

    def test_treasury_transfer_create(self):
        """Test: treasury transfer create."""
        target = GovernmentBankAccount.objects.create(
            account_code="TSA-002", bank_name="Commercial Bank",
            account_name="Project Account", account_number="87654321",
            account_type="project", organization=self.org,
            current_balance=Decimal("500000.00"), gl_account=self.bank_gl_acct,
            status="active",
        )
        transfer = TreasuryTransfer.objects.create(
            reference="TT-2026-0001", transfer_date=date(2026, 2, 1),
            from_account=self.treasury_account, to_account=target,
            amount=Decimal("100000.00"), purpose="Cash sweep",
            status="draft", prepared_by=self.preparer,
        )
        self.assertEqual(transfer.amount, Decimal("100000.00"))

    def test_transfer_same_account_rejected(self):
        """Test: transfer same account rejected."""
        with self.assertRaises(ValidationError):
            transfer = TreasuryTransfer(
                reference="TT-2026-0002", transfer_date=date(2026, 2, 1),
                from_account=self.treasury_account, to_account=self.treasury_account,
                amount=Decimal("100000.00"), purpose="Bad",
                status="draft", prepared_by=self.preparer,
            )
            transfer.full_clean()

    def test_transfer_exceeds_balance_rejected(self):
        """Test: transfer exceeds balance rejected."""
        target = GovernmentBankAccount.objects.create(
            account_code="TSA-003", bank_name="Commercial Bank",
            account_name="Project Account", account_number="87654322",
            account_type="project", organization=self.org,
            current_balance=Decimal("500000.00"), gl_account=self.bank_gl_acct,
            status="active",
        )
        with self.assertRaises(ValidationError):
            transfer = TreasuryTransfer(
                reference="TT-2026-0003", transfer_date=date(2026, 2, 1),
                from_account=self.treasury_account, to_account=target,
                amount=Decimal("2000000.00"), purpose="Too much",
                status="draft", prepared_by=self.preparer,
            )
            transfer.full_clean()

    def test_execute_transfer_updates_balances(self):
        """Test: execute transfer updates balances."""
        target = GovernmentBankAccount.objects.create(
            account_code="TSA-004", bank_name="Commercial Bank",
            account_name="Project Account", account_number="87654323",
            account_type="project", organization=self.org,
            current_balance=Decimal("500000.00"), gl_account=self.bank_gl_acct,
            status="active",
        )
        transfer = TreasuryTransfer.objects.create(
            reference="TT-2026-0004", transfer_date=date(2026, 2, 1),
            from_account=self.treasury_account, to_account=target,
            amount=Decimal("100000.00"), purpose="Cash sweep",
            status="approved", prepared_by=self.preparer,
            approved_by=self.approver,
        )
        execute_transfer(transfer, self.agd_user)
        transfer.refresh_from_db()
        self.treasury_account.refresh_from_db()
        target.refresh_from_db()
        self.assertEqual(transfer.status, "executed")
        self.assertEqual(self.treasury_account.current_balance, Decimal("900000.00"))
        self.assertEqual(target.current_balance, Decimal("600000.00"))

    def test_calculate_daily_treasury_position(self):
        """Test: calculate daily treasury position."""
        pos = calculate_daily_treasury_position(date(2026, 2, 1))
        self.assertEqual(pos.position_date, date(2026, 2, 1))
        self.assertEqual(pos.total_bank_cash, Decimal("1000000.00"))

    def test_payment_schedule_create(self):
        """Test: payment schedule create."""
        # Build an authorized voucher first
        supplier = Supplier.objects.create(
            supplier_code="SUP-TS", legal_name="Treasury Supplier", status="active",
            bank_name="CBG", bank_account_name="Treasury Supplier",
            bank_account_number="SUP-TS-ACC",
        )
        from budget.models import BudgetVersion, BudgetLine
        budget_ver = BudgetVersion.objects.create(
            name="CBMS 2026 Approved", fiscal_year=self.fy, version_type="approved",
            status="approved", created_by=self.preparer,
        )
        line = BudgetLine.objects.create(
            version=budget_ver, organization=self.org, account=self.bank_gl_acct,
            approved_amount=Decimal("2000000.00"),
        )
        req = PurchaseRequisition.objects.create(
            reference="PR-TS-001", organization=self.org, fiscal_year=self.fy,
            budget_line=line, purpose="Supplies", requested_by=self.preparer,
            status="submitted", total_amount=Decimal("50000.00"),
        )
        from procurement.models import PurchaseRequisitionItem
        PurchaseRequisitionItem.objects.create(
            requisition=req, description="Supplies", quantity=Decimal("1"),
            unit="lot", estimated_unit_price=Decimal("50000.00"),
        )
        approve_requisition(req, self.approver)
        po = create_po_from_requisition(
            req, supplier, date(2026, 2, 1), date(2026, 2, 15), "Net 30", self.approver,
        )
        # Receive goods so three-way match passes
        po_item = po.items.first()
        po_item.received_quantity = po_item.quantity
        po_item.save(update_fields=["received_quantity"])
        inv = SupplierInvoice.objects.create(
            reference="INV-TS-001", supplier=supplier,
            supplier_invoice_number="INV-TS-001", invoice_date=date(2026, 2, 1),
            due_date=date(2026, 3, 1), purchase_order=po, organization=self.org,
            gross_amount=Decimal("50000.00"), status="draft", created_by=self.preparer,
        )
        submit_invoice(inv, self.preparer)
        approve_invoice(inv, self.approver)
        pv = create_payment_voucher(inv, self.preparer)
        submit_voucher(pv, self.preparer)
        mda_approve_1(pv, self.mda1_user())
        mda_approve_2(pv, self.mda2_user())
        agd_approve_1(pv, self.agd_user)
        agd_approve_2(pv, self.agd_user2)
        pv.refresh_from_db()
        self.assertEqual(pv.status, "authorized")

        schedule = PaymentSchedule.objects.create(
            reference="TPS-2026-0001", voucher=pv, scheduled_date=date(2026, 2, 15),
            priority=2, status="queued", scheduled_by=self.preparer,
        )
        self.assertEqual(schedule.status, "queued")

    def mda1_user(self):
        """mda1 user."""
        u = User.objects.create_user("mda1-ts", "mda1-ts@test.gov.gm", "pass")
        u.organization = self.org
        u.groups.add(self.g1)
        u.save()
        return u

    def mda2_user(self):
        """mda2 user."""
        u = User.objects.create_user("mda2-ts", "mda2-ts@test.gov.gm", "pass")
        u.organization = self.org
        u.groups.add(self.g2)
        u.save()
        return u

    def test_bank_statement_create(self):
        """Test: bank statement create."""
        stmt = BankStatement.objects.create(
            reference="BST-2026-0001", bank_account=self.treasury_account,
            statement_date=date(2026, 1, 31), opening_balance=Decimal("1000000.00"),
            closing_balance=Decimal("950000.00"), status="draft", imported_by=self.preparer,
        )
        self.assertEqual(stmt.reference, "BST-2026-0001")

    def test_bank_statement_line_cannot_have_both_debit_and_credit(self):
        """Test: bank statement line cannot have both debit and credit."""
        stmt = BankStatement.objects.create(
            reference="BST-2026-0002", bank_account=self.treasury_account,
            statement_date=date(2026, 1, 31), opening_balance=Decimal("1000000.00"),
            closing_balance=Decimal("950000.00"), status="draft", imported_by=self.preparer,
        )
        with self.assertRaises(ValidationError):
            BankStatementLine(
                statement=stmt, transaction_date=date(2026, 1, 15),
                description="Bad line", debit=Decimal("100"), credit=Decimal("50"),
            ).full_clean()

    def test_bank_reconciliation_create(self):
        """Test: bank reconciliation create."""
        stmt = BankStatement.objects.create(
            reference="BST-2026-0003", bank_account=self.treasury_account,
            statement_date=date(2026, 1, 31), opening_balance=Decimal("1000000.00"),
            closing_balance=Decimal("1000000.00"), status="draft", imported_by=self.preparer,
        )
        rec = BankReconciliation.objects.create(
            reference="BRC-2026-0001", bank_account=self.treasury_account,
            statement=stmt, reconciliation_date=date(2026, 1, 31),
            book_balance=Decimal("1000000.00"), statement_balance=Decimal("1000000.00"),
            difference=Decimal("0.00"), prepared_by=self.preparer,
        )
        self.assertEqual(rec.difference, Decimal("0.00"))

    def test_reconciliation_difference_must_match_formula(self):
        """Test: reconciliation difference must match formula."""
        stmt = BankStatement.objects.create(
            reference="BST-2026-0004", bank_account=self.treasury_account,
            statement_date=date(2026, 1, 31), opening_balance=Decimal("1000000.00"),
            closing_balance=Decimal("1000000.00"), status="draft", imported_by=self.preparer,
        )
        with self.assertRaises(ValidationError):
            BankReconciliation(
                reference="BRC-2026-0002", bank_account=self.treasury_account,
                statement=stmt, reconciliation_date=date(2026, 1, 31),
                book_balance=Decimal("1000000.00"), statement_balance=Decimal("1000000.00"),
                outstanding_payments=Decimal("50000.00"),
                adjusted_bank_balance=Decimal("1000000.00"), difference=Decimal("1000.00"),
                prepared_by=self.preparer,
            ).full_clean()
