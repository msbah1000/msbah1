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
from procurement.models import (
    Supplier, PurchaseRequisition, PurchaseRequisitionItem, PurchaseOrder,
    PurchaseOrderItem, GoodsReceipt, GoodsReceiptItem,
)
from procurement.services import submit_requisition, approve_requisition, create_po_from_requisition, confirm_goods_receipt
from commitments.services import submit_commitment, approve_commitment


class ProcurementTest(TestCase):
    """ProcurementTest."""
    def setUp(self):
        """setUp."""
        self.preparer = User.objects.create_user("prep", "prep@test.gov.gm", "pass")
        self.approver = User.objects.create_user("appr", "appr@test.gov.gm", "pass")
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

    def test_supplier_create(self):
        """Test: supplier create."""
        self.assertEqual(self.supplier.status, "active")
        self.assertEqual(self.supplier.supplier_code, "SUP-001")

    def test_supplier_code_unique(self):
        """Test: supplier code unique."""
        with self.assertRaises(Exception):
            Supplier.objects.create(
                supplier_code="SUP-001", legal_name="Dup Supplier", status="active",
            )

    def test_purchase_requisition_create(self):
        """Test: purchase requisition create."""
        req = PurchaseRequisition.objects.create(
            reference="PR-2026-0001", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, purpose="Office supplies", requested_by=self.preparer,
            status="draft", total_amount=Decimal("50000.00"),
        )
        PurchaseRequisitionItem.objects.create(
            requisition=req, description="Paper", quantity=Decimal("100"),
            unit="ream", estimated_unit_price=Decimal("500.00"),
        )
        self.assertEqual(req.total_amount, Decimal("50000.00"))

    def test_requisition_budget_line_wrong_org_rejected(self):
        """Test: requisition budget line wrong org rejected."""
        other_org = OrganizationUnit.objects.create(
            code="BE06", name="Ministry Six", unit_type="ministry", be_code="06",
        )
        other_line = BudgetLine.objects.create(
            version=self.budget_ver, organization=other_org, account=self.expense_acct,
            approved_amount=Decimal("1000000.00"),
        )
        with self.assertRaises(ValidationError):
            req = PurchaseRequisition(
                reference="PR-2026-0002", organization=self.org, fiscal_year=self.fy,
                budget_line=other_line, purpose="Test", requested_by=self.preparer,
                status="draft",
            )
            req.full_clean()

    def test_submit_requisition(self):
        """Test: submit requisition."""
        req = PurchaseRequisition.objects.create(
            reference="PR-2026-0003", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, purpose="Office supplies", requested_by=self.preparer,
            status="draft", total_amount=Decimal("50000.00"),
        )
        PurchaseRequisitionItem.objects.create(
            requisition=req, description="Paper", quantity=Decimal("100"),
            unit="ream", estimated_unit_price=Decimal("500.00"),
        )
        submit_requisition(req, self.preparer)
        req.refresh_from_db()
        self.assertEqual(req.status, "submitted")

    def test_approve_requisition_creates_commitment(self):
        """Test: approve requisition creates commitment."""
        req = PurchaseRequisition.objects.create(
            reference="PR-2026-0004", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, purpose="Office supplies", requested_by=self.preparer,
            status="submitted", total_amount=Decimal("50000.00"),
        )
        PurchaseRequisitionItem.objects.create(
            requisition=req, description="Paper", quantity=Decimal("100"),
            unit="ream", estimated_unit_price=Decimal("500.00"),
        )
        commitment = approve_requisition(req, self.approver)
        req.refresh_from_db()
        self.assertEqual(req.status, "approved")
        self.assertIsNotNone(req.commitment)
        self.assertEqual(commitment.amount, Decimal("50000.00"))

    def test_approve_requisition_requester_cannot_approve(self):
        """Test: approve requisition requester cannot approve."""
        req = PurchaseRequisition.objects.create(
            reference="PR-2026-0005", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, purpose="Office supplies", requested_by=self.preparer,
            status="submitted", total_amount=Decimal("50000.00"),
        )
        PurchaseRequisitionItem.objects.create(
            requisition=req, description="Paper", quantity=Decimal("100"),
            unit="ream", estimated_unit_price=Decimal("500.00"),
        )
        with self.assertRaises(ValueError):
            approve_requisition(req, self.preparer)

    def test_requisition_item_negative_quantity_rejected(self):
        """Test: requisition item negative quantity rejected."""
        req = PurchaseRequisition.objects.create(
            reference="PR-2026-0006", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, purpose="Test", requested_by=self.preparer,
            status="draft",
        )
        item = PurchaseRequisitionItem(
            requisition=req, description="Bad item", quantity=Decimal("-10"),
            unit="pcs", estimated_unit_price=Decimal("100"),
        )
        with self.assertRaises(ValidationError):
            item.full_clean()

    def test_create_po_from_requisition(self):
        """Test: create po from requisition."""
        req = PurchaseRequisition.objects.create(
            reference="PR-2026-0007", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, purpose="Office supplies", requested_by=self.preparer,
            status="submitted", total_amount=Decimal("50000.00"),
        )
        PurchaseRequisitionItem.objects.create(
            requisition=req, description="Paper", quantity=Decimal("100"),
            unit="ream", estimated_unit_price=Decimal("500.00"),
        )
        approve_requisition(req, self.approver)
        po = create_po_from_requisition(
            req, self.supplier, date(2026, 2, 1), date(2026, 2, 15), "Net 30", self.approver,
        )
        req.refresh_from_db()
        self.assertEqual(po.status, "issued")
        self.assertEqual(po.total_amount, Decimal("50000.00"))
        self.assertEqual(req.status, "converted")
        self.assertEqual(po.items.count(), 1)
        self.assertEqual(po.items.first().line_total, Decimal("50000.00"))

    def test_create_po_unapproved_requisition_rejected(self):
        """Test: create po unapproved requisition rejected."""
        req = PurchaseRequisition.objects.create(
            reference="PR-2026-0008", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, purpose="Test", requested_by=self.preparer,
            status="draft", total_amount=Decimal("50000.00"),
        )
        with self.assertRaises(ValueError):
            create_po_from_requisition(
                req, self.supplier, date(2026, 2, 1), date(2026, 2, 15),
                "Net 30", self.approver,
            )

    def test_goods_receipt_confirm(self):
        """Test: goods receipt confirm."""
        req = PurchaseRequisition.objects.create(
            reference="PR-2026-0009", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, purpose="Office supplies", requested_by=self.preparer,
            status="submitted", total_amount=Decimal("50000.00"),
        )
        PurchaseRequisitionItem.objects.create(
            requisition=req, description="Paper", quantity=Decimal("100"),
            unit="ream", estimated_unit_price=Decimal("500.00"),
        )
        approve_requisition(req, self.approver)
        po = create_po_from_requisition(
            req, self.supplier, date(2026, 2, 1), date(2026, 2, 15), "Net 30", self.approver,
        )
        grn = GoodsReceipt.objects.create(
            reference="GRN-2026-0001", purchase_order=po, delivery_note="DN-001",
            received_date=date(2026, 2, 10), received_by=self.approver,
            status="draft", remarks="All received",
        )
        GoodsReceiptItem.objects.create(
            goods_receipt=grn, po_item=po.items.first(),
            quantity_received=Decimal("100"), accepted_quantity=Decimal("100"),
            rejected_quantity=Decimal("0"),
        )
        confirm_goods_receipt(grn, self.approver)
        grn.refresh_from_db()
        po.refresh_from_db()
        self.assertEqual(grn.status, "confirmed")
        self.assertEqual(po.status, "received")
        self.assertEqual(po.items.first().received_quantity, Decimal("100"))

    def test_goods_receipt_accepted_plus_rejected_must_equal_received(self):
        """Test: goods receipt accepted plus rejected must equal received."""
        req = PurchaseRequisition.objects.create(
            reference="PR-2026-0010", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, purpose="Test", requested_by=self.preparer,
            status="submitted", total_amount=Decimal("50000.00"),
        )
        PurchaseRequisitionItem.objects.create(
            requisition=req, description="Paper", quantity=Decimal("100"),
            unit="ream", estimated_unit_price=Decimal("500.00"),
        )
        approve_requisition(req, self.approver)
        po = create_po_from_requisition(
            req, self.supplier, date(2026, 2, 1), date(2026, 2, 15), "Net 30", self.approver,
        )
        grn = GoodsReceipt.objects.create(
            reference="GRN-2026-0002", purchase_order=po, delivery_note="DN-002",
            received_date=date(2026, 2, 10), received_by=self.approver,
            status="draft",
        )
        gri = GoodsReceiptItem(
            goods_receipt=grn, po_item=po.items.first(),
            quantity_received=Decimal("100"), accepted_quantity=Decimal("60"),
            rejected_quantity=Decimal("50"),
        )
        with self.assertRaises(ValidationError):
            gri.full_clean()
