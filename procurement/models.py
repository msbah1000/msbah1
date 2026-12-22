"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class Supplier(models.Model):
    """Supplier."""
    STATUS = [("active","Active"),("suspended","Suspended"),("inactive","Inactive")]
    supplier_code = models.CharField(max_length=40, unique=True)
    legal_name = models.CharField(max_length=200)
    trading_name = models.CharField(max_length=200, blank=True)
    registration_number = models.CharField(max_length=80, blank=True)
    tax_id = models.CharField(max_length=80, blank=True)
    address = models.TextField(blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    bank_name = models.CharField(max_length=120, blank=True)
    bank_account_name = models.CharField(max_length=150, blank=True)
    bank_account_number = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="active")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        ordering = ["legal_name"]

    def __str__(self):
        """str."""
        return f"{self.supplier_code} - {self.legal_name}"

class PurchaseRequisition(models.Model):
    """PurchaseRequisition."""
    STATUS = [
        ("draft","Draft"),("submitted","Submitted"),("approved","Approved"),
        ("rejected","Rejected"),("converted","Converted to Purchase Order"),("cancelled","Cancelled")
    ]
    reference = models.CharField(max_length=50, unique=True)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    budget_line = models.ForeignKey("budget.BudgetLine", on_delete=models.PROTECT)
    purpose = models.CharField(max_length=250)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="purchase_requisitions")
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    total_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    commitment = models.ForeignKey("commitments.Commitment", on_delete=models.SET_NULL, null=True, blank=True, related_name="requisitions")
    created_at = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="approved_requisitions")
    approved_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        """str."""
        return self.reference

    def clean(self):
        """clean."""
        if self.organization_id and self.budget_line_id and self.budget_line.organization_id != self.organization_id:
            raise ValidationError("Selected budget line does not belong to this organization.")
        if self.fiscal_year_id and self.budget_line_id and self.budget_line.version.fiscal_year_id != self.fiscal_year_id:
            raise ValidationError("Selected budget line does not belong to this fiscal year.")

class PurchaseRequisitionItem(models.Model):
    """PurchaseRequisitionItem."""
    requisition = models.ForeignKey(PurchaseRequisition, on_delete=models.CASCADE, related_name="items")
    description = models.CharField(max_length=250)
    quantity = models.DecimalField(max_digits=14, decimal_places=2)
    unit = models.CharField(max_length=30, default="Each")
    estimated_unit_price = models.DecimalField(max_digits=18, decimal_places=2)

    @property
    def line_total(self):
        """line total."""
        return self.quantity * self.estimated_unit_price

    def clean(self):
        """clean."""
        if self.quantity <= 0 or self.estimated_unit_price < 0:
            raise ValidationError("Quantity must be positive and price cannot be negative.")

class PurchaseOrder(models.Model):
    """PurchaseOrder."""
    STATUS = [
        ("draft","Draft"),("issued","Issued"),("partially_received","Partially Received"),
        ("received","Fully Received"),("closed","Closed"),("cancelled","Cancelled")
    ]
    reference = models.CharField(max_length=50, unique=True)
    requisition = models.ForeignKey(PurchaseRequisition, on_delete=models.PROTECT, related_name="purchase_orders")
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchase_orders")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    commitment = models.ForeignKey("commitments.Commitment", on_delete=models.PROTECT, related_name="purchase_orders")
    order_date = models.DateField()
    expected_delivery_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=30, choices=STATUS, default="draft")
    total_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    terms = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="purchase_orders_created")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """str."""
        return self.reference

class PurchaseOrderItem(models.Model):
    """PurchaseOrderItem."""
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="items")
    description = models.CharField(max_length=250)
    quantity = models.DecimalField(max_digits=14, decimal_places=2)
    unit = models.CharField(max_length=30, default="Each")
    unit_price = models.DecimalField(max_digits=18, decimal_places=2)
    received_quantity = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    @property
    def line_total(self):
        """line total."""
        return self.quantity * self.unit_price

    @property
    def outstanding_quantity(self):
        """outstanding quantity."""
        return max(self.quantity - self.received_quantity, Decimal("0.00"))

class GoodsReceipt(models.Model):
    """GoodsReceipt."""
    STATUS = [("draft","Draft"),("confirmed","Confirmed"),("rejected","Rejected")]
    reference = models.CharField(max_length=50, unique=True)
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.PROTECT, related_name="goods_receipts")
    delivery_note = models.CharField(max_length=100, blank=True)
    received_date = models.DateField()
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="goods_receipts")
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """str."""
        return self.reference

class GoodsReceiptItem(models.Model):
    """GoodsReceiptItem."""
    goods_receipt = models.ForeignKey(GoodsReceipt, on_delete=models.CASCADE, related_name="items")
    po_item = models.ForeignKey(PurchaseOrderItem, on_delete=models.PROTECT)
    quantity_received = models.DecimalField(max_digits=14, decimal_places=2)
    accepted_quantity = models.DecimalField(max_digits=14, decimal_places=2)
    rejected_quantity = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    remarks = models.CharField(max_length=250, blank=True)

    def clean(self):
        """clean."""
        if self.quantity_received <= 0:
            raise ValidationError("Received quantity must be greater than zero.")
        if self.accepted_quantity + self.rejected_quantity != self.quantity_received:
            raise ValidationError("Accepted plus rejected quantity must equal received quantity.")
        if self.accepted_quantity > self.po_item.outstanding_quantity:
            raise ValidationError("Accepted quantity exceeds outstanding PO quantity.")
