from datetime import date
from decimal import Decimal

from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from budget.models import BudgetLine, BudgetVersion
from cash_planning.models import CashPlan, CashPlanMonth, CashWarrant, MonthlyRelease, ReleaseAllocation
from cash_planning.services import (
    approve_cash_plan, approve_warrant, release_monthly_limit,
    submit_cash_plan, submit_warrant,
)
from coa.models import Account, ChartOfAccountsVersion
from ledger.models import AccountingPeriod, FiscalYear, PostingConfiguration
from organizations.models import OrganizationUnit
from payables.models import SupplierInvoice
from payables.services import (
    approve_invoice, agd_approve_1, agd_approve_2, create_payment_voucher,
    mda_approve_1, mda_approve_2, submit_invoice, submit_voucher,
)
from procurement.models import (
    GoodsReceipt, GoodsReceiptItem, PurchaseRequisition,
    PurchaseRequisitionItem, Supplier,
)
from procurement.services import (
    approve_requisition, confirm_goods_receipt, create_po_from_requisition,
    submit_requisition,
)
from treasury.models import (
    BankStatement, BankStatementLine, GovernmentBankAccount,
    PaymentSchedule,
)
from treasury.services import (
    approve_batch, approve_schedule, auto_match_statement, build_reconciliation,
    complete_payment_item, create_batch_from_schedules, release_batch,
    review_reconciliation, submit_batch,
)


class FinancialFlowEndToEndTest(TestCase):
    """Exercise appropriation-to-cash-release, procurement, payment, and reconciliation."""

    def setUp(self):
        today = timezone.localdate()
        self.today = today
        self.fy = FiscalYear.objects.create(
            name=str(today.year), start_date=date(today.year, 1, 1),
            end_date=date(today.year, 12, 31), is_current=True,
        )
        AccountingPeriod.objects.create(
            fiscal_year=self.fy, period_no=1, name="Current fiscal year",
            start_date=date(today.year, 1, 1), end_date=date(today.year, 12, 31), is_open=True,
        )
        self.mda = OrganizationUnit.objects.create(
            code="E2E05", name="End-to-end MDA", unit_type="ministry", be_code="05",
        )
        finance = OrganizationUnit.objects.create(
            code="E2E01", name="Finance", unit_type="ministry", be_code="01",
        )
        self.agd = OrganizationUnit.objects.create(
            code="E2EAGD", name="Accountant General's Department",
            unit_type="department", parent=finance,
        )

        self.preparer = self.make_user("e2e-preparer", self.mda)
        self.requester = self.make_user("e2e-requester", self.mda)
        self.mda1 = self.make_user("e2e-mda1", self.mda, "MDA Voucher Approver 1")
        self.mda2 = self.make_user("e2e-mda2", self.mda, "MDA Voucher Approver 2")
        self.central = self.make_user("e2e-central", self.agd, "AGD Voucher Approver 1", "AGD Payment Officer")
        self.central2 = self.make_user("e2e-central2", self.agd, "AGD Voucher Approver 2")
        self.reviewer = self.make_user("e2e-reviewer", self.agd)
        self.reconciler = self.make_user("e2e-reconciler", self.agd)
        self.system_user = User.objects.create_superuser("e2e-admin", "e2e-admin@example.test", "test-pass-123")

        coa = ChartOfAccountsVersion.objects.create(
            code=f"E2E-{today.year}", name="End-to-end chart", effective_from=today,
            status="active",
        )
        self.expense = Account.objects.create(
            code="E2E6101", name="Supplies expense", account_type="expense",
            posting_allowed=True, active=True, coa_version=coa,
        )
        self.ap_control = Account.objects.create(
            code="E2E2101", name="Accounts payable", account_type="liability",
            posting_allowed=True, active=True, coa_version=coa,
        )
        self.bank_gl = Account.objects.create(
            code="E2E1101", name="Treasury bank", account_type="asset",
            posting_allowed=True, active=True, coa_version=coa,
        )
        PostingConfiguration.objects.create(
            organization=self.mda, accounts_payable_account=self.ap_control,
            accounts_receivable_account=self.ap_control, default_bank_account=self.bank_gl,
            active=True,
        )
        PostingConfiguration.objects.create(
            organization=None, accounts_payable_account=self.ap_control,
            accounts_receivable_account=self.ap_control, default_bank_account=self.bank_gl,
            active=True,
        )
        self.bank = GovernmentBankAccount.objects.create(
            account_code="E2E-TSA", bank_name="Test Central Bank", account_name="TSA",
            account_number="E2E-0001", account_type="tsa", organization=self.agd,
            current_balance=Decimal("10000.00"), gl_account=self.bank_gl,
            is_primary_treasury_account=True, is_tsa_member=True,
        )
        version = BudgetVersion.objects.create(
            name="End-to-end approved budget", fiscal_year=self.fy,
            version_type="approved", status="approved", created_by=self.system_user,
        )
        self.budget_line = BudgetLine.objects.create(
            version=version, organization=self.mda, account=self.expense,
            approved_amount=Decimal("1000.00"),
        )

    @staticmethod
    def make_user(username, organization, *groups):
        user = User.objects.create_user(username, f"{username}@example.test", "test-pass-123")
        user.organization = organization
        user.save(update_fields=["organization"])
        for name in groups:
            group, _ = Group.objects.get_or_create(name=name)
            user.groups.add(group)
        return user

    def test_budget_cash_release_procurement_payment_and_reconciliation(self):
        amount = Decimal("100.00")

        plan = CashPlan.objects.create(
            reference="E2E-CP", fiscal_year=self.fy, organization=self.mda, quarter=1,
            planned_recurrent=amount, total_required=amount, prepared_by=self.preparer,
        )
        CashPlanMonth.objects.create(cash_plan=plan, month_number=1, amount=amount)
        submit_cash_plan(plan, self.preparer)
        approve_cash_plan(plan, self.system_user)

        warrant = CashWarrant.objects.create(
            reference="E2E-CW", fiscal_year=self.fy, organization=self.mda,
            quarter=1, cash_plan=plan, amount_requested=amount,
            purpose="Approved procurement cash", requested_by=self.preparer,
        )
        submit_warrant(warrant, self.preparer)
        approve_warrant(warrant, self.system_user)
        release = MonthlyRelease.objects.create(
            reference="E2E-MR", warrant=warrant, month_number=1, amount=amount,
        )
        ReleaseAllocation.objects.create(
            monthly_release=release, budget_line=self.budget_line, amount=amount,
        )
        release_monthly_limit(release, self.system_user)

        supplier = Supplier.objects.create(
            supplier_code="E2E-SUP", legal_name="End-to-end Supplier", status="active",
            bank_name="Test Bank", bank_account_name="Supplier", bank_account_number="SUP-01",
        )
        req = PurchaseRequisition.objects.create(
            reference="E2E-PR", organization=self.mda, fiscal_year=self.fy,
            budget_line=self.budget_line, purpose="Office supplies", requested_by=self.requester,
        )
        PurchaseRequisitionItem.objects.create(
            requisition=req, description="Paper", quantity=Decimal("1"),
            unit="box", estimated_unit_price=amount,
        )
        submit_requisition(req, self.requester)
        approve_requisition(req, self.system_user)
        po = create_po_from_requisition(
            req, supplier, self.today, self.today, "Net 30", self.system_user,
        )
        po_item = po.items.get()
        receipt = GoodsReceipt.objects.create(
            reference="E2E-GRN", purchase_order=po, received_date=self.today,
            received_by=self.requester,
        )
        GoodsReceiptItem.objects.create(
            goods_receipt=receipt, po_item=po_item, quantity_received=1,
            accepted_quantity=1, rejected_quantity=0,
        )
        confirm_goods_receipt(receipt, self.requester)

        invoice = SupplierInvoice.objects.create(
            reference="E2E-INV", supplier=supplier, supplier_invoice_number="E2E-INV-1",
            invoice_date=self.today, purchase_order=po, organization=self.mda,
            gross_amount=amount, created_by=self.preparer,
        )
        submit_invoice(invoice, self.preparer)
        approve_invoice(invoice, self.system_user)
        voucher = create_payment_voucher(invoice, self.preparer)
        submit_voucher(voucher, self.preparer)
        mda_approve_1(voucher, self.mda1)
        mda_approve_2(voucher, self.mda2)
        agd_approve_1(voucher, self.central)
        agd_approve_2(voucher, self.central2)

        schedule = PaymentSchedule.objects.create(
            reference="E2E-SCHEDULE", voucher=voucher, scheduled_date=self.today,
            scheduled_by=self.central,
        )
        approve_schedule(schedule, self.central2)
        schedule.refresh_from_db()
        batch = create_batch_from_schedules(
            schedules=[schedule], bank_account=self.bank, batch_date=self.today,
            description="End-to-end payment", user=self.central,
        )
        batch.bank_reference = "E2E-BANK-REF"
        batch.save(update_fields=["bank_reference"])
        submit_batch(batch, self.central)
        approve_batch(batch, self.central2)
        release_batch(batch, self.central)

        payment_item = batch.items.get()
        complete_payment_item(payment_item, self.central, "E2E-BANK-REF")
        self.bank.refresh_from_db()
        statement = BankStatement.objects.create(
            reference="E2E-BST", bank_account=self.bank, statement_date=self.today,
            opening_balance=self.bank.current_balance + amount,
            closing_balance=self.bank.current_balance, imported_by=self.central,
        )
        BankStatementLine.objects.create(
            statement=statement, transaction_date=self.today, bank_reference="E2E-BANK-REF",
            description="Supplier payment", debit=amount,
        )
        self.assertEqual(auto_match_statement(statement), 1)
        reconciliation = build_reconciliation(statement, self.central)
        review_reconciliation(reconciliation, self.reviewer)
        from treasury.services import approve_reconciliation
        approve_reconciliation(reconciliation, self.reconciler)
        reconciliation.refresh_from_db()
        self.assertEqual(reconciliation.status, "approved")
        self.assertEqual(reconciliation.difference, Decimal("0.00"))

    def test_bank_release_rejects_unapproved_batch(self):
        from django.core.exceptions import ValidationError
        from treasury.models import PaymentBatch
        from treasury.services import release_batch

        batch = PaymentBatch.objects.create(
            reference="E2E-DRAFT-BATCH", bank_account=self.bank, batch_date=self.today,
            description="Draft batch must not be released", total_amount=Decimal("10.00"),
            bank_reference="E2E-DRAFT-REF", prepared_by=self.central,
        )
        with self.assertRaises((ValueError, ValidationError)):
            release_batch(batch, self.central2)
        batch.refresh_from_db()
        self.assertEqual(batch.status, "draft")

    def test_reconciliation_rejects_unmatched_bank_line(self):
        from treasury.models import BankReconciliation
        from treasury.services import approve_reconciliation

        statement = BankStatement.objects.create(
            reference="E2E-UNMATCHED-BST", bank_account=self.bank,
            statement_date=self.today, opening_balance=Decimal("10000.00"),
            closing_balance=Decimal("10000.00"), imported_by=self.central,
        )
        BankStatementLine.objects.create(
            statement=statement, transaction_date=self.today,
            description="Unmatched bank debit", debit=Decimal("1.00"),
        )
        reconciliation = BankReconciliation.objects.create(
            reference="E2E-UNMATCHED-REC", bank_account=self.bank, statement=statement,
            reconciliation_date=self.today, book_balance=Decimal("10000.00"),
            statement_balance=Decimal("10000.00"), adjusted_bank_balance=Decimal("10000.00"),
            difference=Decimal("0.00"), status="reviewed", prepared_by=self.preparer,
            reviewed_by=self.reviewer,
        )
        with self.assertRaises(ValueError):
            approve_reconciliation(reconciliation, self.reconciler)
        reconciliation.refresh_from_db()
        statement.refresh_from_db()
        self.assertEqual(reconciliation.status, "reviewed")
        self.assertEqual(statement.status, "draft")
