"""Module: tests.
"""
from django.test import TestCase
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear, AccountingPeriod, PostingConfiguration
from coa.models import Account, ChartOfAccountsVersion
from budget.models import BudgetVersion, BudgetLine
from procurement.models import Supplier, PurchaseRequisition, PurchaseRequisitionItem, PurchaseOrder
from payables.models import SupplierInvoice, PaymentVoucher, InvoiceMatchResult
from payables.services import (
    run_three_way_match, submit_invoice, approve_invoice, create_payment_voucher,
    submit_voucher, mda_approve_1, mda_approve_2, agd_approve_1, agd_approve_2,
    mark_voucher_paid, approve_voucher, authorize_voucher,
)
from commitments.services import submit_commitment, approve_commitment
from procurement.services import submit_requisition, approve_requisition, create_po_from_requisition


class PayablesTest(TestCase):
    """PayablesTest."""
    def setUp(self):
        """setUp."""
        self.preparer = User.objects.create_user("prep", "prep@test.gov.gm", "pass")
        self.mda1 = User.objects.create_user("mda1", "mda1@test.gov.gm", "pass")
        self.mda2 = User.objects.create_user("mda2", "mda2@test.gov.gm", "pass")
        self.admin = User.objects.create_superuser("admin", "admin@test.gov.gm", "pass")
        self.org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        self.preparer.organization = self.org
        self.preparer.save()
        self.mda1.organization = self.org
        self.mda1.save()
        self.mda2.organization = self.org
        self.mda2.save()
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
        self.agd_user = User.objects.create_user("agd1", "agd1@test.gov.gm", "pass")
        self.agd_user.organization = self.agd
        self.agd_user.save()
        self.agd2 = User.objects.create_user("agd2", "agd2@test.gov.gm", "pass")
        self.agd2.organization = self.agd
        self.agd2.save()
        # Groups for voucher approval roles
        g1 = Group.objects.create(name="MDA Voucher Approver 1")
        g2 = Group.objects.create(name="MDA Voucher Approver 2")
        g3 = Group.objects.create(name="AGD Voucher Approver 1")
        g4 = Group.objects.create(name="AGD Voucher Approver 2")
        g5 = Group.objects.create(name="AGD Payment Officer")
        self.mda1.groups.add(g1)
        self.mda2.groups.add(g2)
        self.preparer.groups.add(g1)  # backward-compat: preparer can also approve
        self.agd_user.groups.add(g3)
        self.agd2.groups.add(g4)
        self.agd2.groups.add(g5)
        self.fy = FiscalYear.objects.create(
            name="2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            is_current=True, is_closed=False,
        )
        AccountingPeriod.objects.create(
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
        self.expense_acct = Account.objects.create(
            code="6101", name="Goods and Services", account_type="expense",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.ap_acct = Account.objects.create(
            code="2201", name="Accounts Payable", account_type="liability",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.ar_acct = Account.objects.create(
            code="2301", name="Accounts Receivable", account_type="asset",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.bank_acct = Account.objects.create(
            code="1102", name="Bank Account", account_type="asset",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        PostingConfiguration.objects.create(
            organization=self.org,
            accounts_payable_account=self.ap_acct,
            accounts_receivable_account=self.ar_acct,
            default_bank_account=self.bank_acct,
            active=True,
        )
        # Government-wide default for AGD and other MDAs without a specific config
        PostingConfiguration.objects.create(
            organization=None,
            accounts_payable_account=self.ap_acct,
            accounts_receivable_account=self.ar_acct,
            default_bank_account=self.bank_acct,
            active=True,
        )
        self.budget_ver = BudgetVersion.objects.create(
            name="CBMS 2026 Approved", fiscal_year=self.fy, version_type="approved",
            status="approved", created_by=self.preparer,
        )
        self.line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("2000000.00"),
        )
        self.supplier = Supplier.objects.create(
            supplier_code="SUP-001", legal_name="Test Supplier Ltd",
            tax_id="TIN-001", status="active",
            bank_name="CBG", bank_account_name="Test Supplier",
            bank_account_number="SUP-001-ACC",
        )
        # Build approved requisition + PO
        self.req = PurchaseRequisition.objects.create(
            reference="PR-2026-0100", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, purpose="Office supplies", requested_by=self.preparer,
            status="submitted", total_amount=Decimal("100000.00"),
        )
        PurchaseRequisitionItem.objects.create(
            requisition=self.req, description="Paper", quantity=Decimal("100"),
            unit="ream", estimated_unit_price=Decimal("1000.00"),
        )
        approve_requisition(self.req, self.admin)
        self.po = create_po_from_requisition(
            self.req, self.supplier, date(2026, 2, 1), date(2026, 2, 15), "Net 30", self.admin,
        )
        # Receive goods so three-way match can pass
        po_item = self.po.items.first()
        po_item.received_quantity = po_item.quantity
        po_item.save(update_fields=["received_quantity"])

    def test_supplier_invoice_create(self):
        """Test: supplier invoice create."""
        inv = SupplierInvoice.objects.create(
            reference="INV-2026-0001", supplier=self.supplier,
            supplier_invoice_number="INV-001", invoice_date=date(2026, 2, 1),
            due_date=date(2026, 3, 1), purchase_order=self.po, organization=self.org,
            gross_amount=Decimal("100000.00"), tax_amount=Decimal("0.00"),
            status="draft", created_by=self.preparer,
        )
        self.assertEqual(inv.net_amount, Decimal("100000.00"))

    def test_invoice_supplier_mismatch_po_rejected(self):
        """Test: invoice supplier mismatch po rejected."""
        other_supplier = Supplier.objects.create(
            supplier_code="SUP-002", legal_name="Other Supplier", status="active",
        )
        with self.assertRaises(ValidationError):
            inv = SupplierInvoice(
                reference="INV-2026-0002", supplier=other_supplier,
                supplier_invoice_number="INV-002", invoice_date=date(2026, 2, 1),
                purchase_order=self.po, organization=self.org,
                gross_amount=Decimal("1000.00"), status="draft", created_by=self.preparer,
            )
            inv.full_clean()

    def test_three_way_match_pass(self):
        """Test: three way match pass."""
        inv = SupplierInvoice.objects.create(
            reference="INV-2026-0003", supplier=self.supplier,
            supplier_invoice_number="INV-003", invoice_date=date(2026, 2, 1),
            due_date=date(2026, 3, 1), purchase_order=self.po, organization=self.org,
            gross_amount=Decimal("100000.00"), tax_amount=Decimal("0.00"),
            status="draft", created_by=self.preparer,
        )
        result = run_three_way_match(inv)
        self.assertEqual(result.result, "passed")
        self.assertEqual(inv.status, "matched")

    def test_three_way_match_invoice_exceeds_po(self):
        """Test: three way match invoice exceeds po."""
        inv = SupplierInvoice.objects.create(
            reference="INV-2026-0004", supplier=self.supplier,
            supplier_invoice_number="INV-004", invoice_date=date(2026, 2, 1),
            due_date=date(2026, 3, 1), purchase_order=self.po, organization=self.org,
            gross_amount=Decimal("200000.00"), tax_amount=Decimal("0.00"),
            status="draft", created_by=self.preparer,
        )
        result = run_three_way_match(inv)
        self.assertEqual(result.result, "failed")

    def test_submit_invoice_requires_match_pass(self):
        """Test: submit invoice requires match pass."""
        inv = SupplierInvoice.objects.create(
            reference="INV-2026-0005", supplier=self.supplier,
            supplier_invoice_number="INV-005", invoice_date=date(2026, 2, 1),
            due_date=date(2026, 3, 1), purchase_order=self.po, organization=self.org,
            gross_amount=Decimal("200000.00"), tax_amount=Decimal("0.00"),
            status="draft", created_by=self.preparer,
        )
        with self.assertRaises(ValueError):
            submit_invoice(inv, self.preparer)

    def test_submit_invoice_success(self):
        """Test: submit invoice success."""
        inv = SupplierInvoice.objects.create(
            reference="INV-2026-0006", supplier=self.supplier,
            supplier_invoice_number="INV-006", invoice_date=date(2026, 2, 1),
            due_date=date(2026, 3, 1), purchase_order=self.po, organization=self.org,
            gross_amount=Decimal("100000.00"), tax_amount=Decimal("0.00"),
            status="draft", created_by=self.preparer,
        )
        submit_invoice(inv, self.preparer)
        inv.refresh_from_db()
        self.assertEqual(inv.status, "submitted")

    def test_approve_invoice_creator_cannot_approve(self):
        """Test: approve invoice creator cannot approve."""
        inv = SupplierInvoice.objects.create(
            reference="INV-2026-0007", supplier=self.supplier,
            supplier_invoice_number="INV-007", invoice_date=date(2026, 2, 1),
            due_date=date(2026, 3, 1), purchase_order=self.po, organization=self.org,
            gross_amount=Decimal("100000.00"), tax_amount=Decimal("0.00"),
            status="draft", created_by=self.preparer,
        )
        submit_invoice(inv, self.preparer)
        with self.assertRaises(ValueError):
            approve_invoice(inv, self.preparer)

    def test_approve_invoice_creates_gl_journal(self):
        """Test: approve invoice creates gl journal."""
        inv = SupplierInvoice.objects.create(
            reference="INV-2026-0008", supplier=self.supplier,
            supplier_invoice_number="INV-008", invoice_date=date(2026, 2, 1),
            due_date=date(2026, 3, 1), purchase_order=self.po, organization=self.org,
            gross_amount=Decimal("100000.00"), tax_amount=Decimal("0.00"),
            status="draft", created_by=self.preparer,
        )
        submit_invoice(inv, self.preparer)
        approve_invoice(inv, self.admin)
        inv.refresh_from_db()
        self.assertEqual(inv.status, "approved")
        self.assertIsNotNone(inv.recognition_journal)
        self.assertEqual(inv.recognition_journal.status, "posted")

    def test_create_payment_voucher(self):
        """Test: create payment voucher."""
        inv = SupplierInvoice.objects.create(
            reference="INV-2026-0009", supplier=self.supplier,
            supplier_invoice_number="INV-009", invoice_date=date(2026, 2, 1),
            due_date=date(2026, 3, 1), purchase_order=self.po, organization=self.org,
            gross_amount=Decimal("100000.00"), tax_amount=Decimal("0.00"),
            status="draft", created_by=self.preparer,
        )
        submit_invoice(inv, self.preparer)
        approve_invoice(inv, self.admin)
        pv = create_payment_voucher(inv, self.preparer)
        self.assertEqual(pv.status, "draft")
        self.assertEqual(pv.net_amount, Decimal("100000.00"))
        self.assertEqual(pv.payee_name, self.supplier.legal_name)

    def test_payment_voucher_be00_rejected(self):
        """Test: payment voucher be00 rejected."""
        inv = SupplierInvoice.objects.create(
            reference="INV-2026-0010", supplier=self.supplier,
            supplier_invoice_number="INV-010", invoice_date=date(2026, 2, 1),
            due_date=date(2026, 3, 1), purchase_order=self.po, organization=self.agd,
            gross_amount=Decimal("100000.00"), tax_amount=Decimal("0.00"),
            status="draft", created_by=self.preparer,
        )
        submit_invoice(inv, self.preparer)
        approve_invoice(inv, self.admin)
        with self.assertRaises(ValidationError):
            PaymentVoucher(
                invoice=inv, organization=self.agd,
                budget_line=self.po.requisition.budget_line,
                purpose=self.po.requisition.purpose,
                amount_excluding_tax=inv.gross_amount,
                tax_vat_amount=inv.tax_amount,
                amount_including_tax=inv.gross_amount + inv.tax_amount,
                payee_name=self.supplier.legal_name,
                gross_amount=inv.gross_amount + inv.tax_amount,
                net_amount=inv.net_amount,
                bank_name=self.supplier.bank_name,
                bank_account_name=self.supplier.bank_account_name,
                bank_account_number=self.supplier.bank_account_number,
                prepared_by=self.preparer,
            ).full_clean()

    def test_four_stage_voucher_workflow(self):
        """Test: four stage voucher workflow."""
        inv = SupplierInvoice.objects.create(
            reference="INV-2026-0011", supplier=self.supplier,
            supplier_invoice_number="INV-011", invoice_date=date(2026, 2, 1),
            due_date=date(2026, 3, 1), purchase_order=self.po, organization=self.org,
            gross_amount=Decimal("100000.00"), tax_amount=Decimal("0.00"),
            status="draft", created_by=self.preparer,
        )
        submit_invoice(inv, self.preparer)
        approve_invoice(inv, self.admin)
        pv = create_payment_voucher(inv, self.preparer)

        # Stage 1: submit
        submit_voucher(pv, self.preparer)
        pv.refresh_from_db()
        self.assertEqual(pv.status, "submitted")

        # Stage 2: MDA Approver 1
        self.mda1.organization = self.org
        self.mda1.save()
        mda_approve_1(pv, self.mda1)
        pv.refresh_from_db()
        self.assertEqual(pv.status, "mda_approved_1")

        # Stage 3: MDA Approver 2
        self.mda2.organization = self.org
        self.mda2.save()
        mda_approve_2(pv, self.mda2)
        pv.refresh_from_db()
        self.assertEqual(pv.status, "mda_approved_2")

        # Stage 4a: AGD Approver 1
        agd_approve_1(pv, self.agd_user)
        pv.refresh_from_db()
        self.assertEqual(pv.status, "agd_approved_1")

        # Stage 4b: AGD Approver 2
        agd_approve_2(pv, self.agd2)
        pv.refresh_from_db()
        self.assertEqual(pv.status, "authorized")

    def test_mark_voucher_paid_requires_agd(self):
        """Test: mark voucher paid requires agd."""
        inv = SupplierInvoice.objects.create(
            reference="INV-2026-0012", supplier=self.supplier,
            supplier_invoice_number="INV-012", invoice_date=date(2026, 2, 1),
            due_date=date(2026, 3, 1), purchase_order=self.po, organization=self.org,
            gross_amount=Decimal("100000.00"), tax_amount=Decimal("0.00"),
            status="draft", created_by=self.preparer,
        )
        submit_invoice(inv, self.preparer)
        approve_invoice(inv, self.admin)
        pv = create_payment_voucher(inv, self.preparer)
        submit_voucher(pv, self.preparer)
        mda_approve_1(pv, self.mda1)
        mda_approve_2(pv, self.mda2)
        agd_approve_1(pv, self.agd_user)
        agd_approve_2(pv, self.agd2)
        # Non-AGD user cannot pay
        with self.assertRaises(PermissionError):
            mark_voucher_paid(pv, self.preparer, "PAY-001")

    def test_backward_compatible_approve_voucher(self):
        """Test: backward compatible approve voucher."""
        # approve_voucher is a callable alias for mda_approve_1
        self.assertTrue(callable(approve_voucher))
