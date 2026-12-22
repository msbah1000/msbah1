"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class SupplierInvoice(models.Model):
    """SupplierInvoice."""
    STATUS = [
        ("draft","Draft"),
        ("matched","Matched"),
        ("exception","Match Exception"),
        ("submitted","Submitted"),
        ("approved","Approved"),
        ("paid","Paid"),
        ("rejected","Rejected"),
        ("cancelled","Cancelled"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    supplier = models.ForeignKey("procurement.Supplier", on_delete=models.PROTECT, related_name="invoices")
    supplier_invoice_number = models.CharField(max_length=100)
    invoice_date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    purchase_order = models.ForeignKey("procurement.PurchaseOrder", on_delete=models.PROTECT, related_name="supplier_invoices")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    gross_amount = models.DecimalField(max_digits=18, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    retention_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    other_deductions = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    match_notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="supplier_invoices_created")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="supplier_invoices_approved")
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    recognition_journal = models.OneToOneField("ledger.JournalEntry", on_delete=models.PROTECT, null=True, blank=True, related_name="ap_invoice_recognition")

    class Meta:
        """Meta."""
        unique_together = ("supplier", "supplier_invoice_number")
        ordering = ["-created_at"]

    def __str__(self):
        """str."""
        return self.reference

    @property
    def net_amount(self):
        """net amount."""
        return self.gross_amount + self.tax_amount - self.retention_amount - self.other_deductions

    def clean(self):
        """clean."""
        if self.gross_amount <= 0:
            raise ValidationError("Gross invoice amount must be greater than zero.")
        if self.purchase_order_id and self.supplier_id and self.purchase_order.supplier_id != self.supplier_id:
            raise ValidationError("Invoice supplier must match the purchase order supplier.")
        if self.organization_id and self.purchase_order_id and self.purchase_order.organization_id != self.organization_id:
            raise ValidationError("Invoice organization must match the purchase order organization.")

class InvoiceMatchResult(models.Model):
    """InvoiceMatchResult."""
    RESULT = [("passed","Passed"),("failed","Failed")]
    invoice = models.OneToOneField(SupplierInvoice, on_delete=models.CASCADE, related_name="match_result")
    po_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    received_value = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    invoice_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    result = models.CharField(max_length=10, choices=RESULT)
    message = models.TextField(blank=True)
    checked_at = models.DateTimeField(auto_now=True)

class PaymentVoucher(models.Model):
    """PaymentVoucher."""
    STATUS = [
        ("draft","Draft"),
        ("submitted","Submitted - Awaiting MDA Approver 1"),
        ("mda_approved_1","MDA Approver 1 Approved"),
        ("mda_approved_2","MDA Approved - Sent to AGD"),
        ("agd_approved_1","AGD Approver 1 Approved"),
        ("authorized","AGD Approver 2 Approved / Authorized"),
        ("paid","Paid"),
        ("rejected","Rejected"),
        ("cancelled","Cancelled"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    invoice = models.OneToOneField(SupplierInvoice, on_delete=models.PROTECT, related_name="payment_voucher")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    budget_line = models.ForeignKey("budget.BudgetLine", on_delete=models.PROTECT, related_name="payment_vouchers", null=True, blank=True)
    purpose = models.CharField(max_length=500)
    amount_excluding_tax = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_vat_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    amount_including_tax = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    payee_name = models.CharField(max_length=200)
    gross_amount = models.DecimalField(max_digits=18, decimal_places=2)
    total_deductions = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=18, decimal_places=2)
    payment_method = models.CharField(max_length=30, choices=[
        ("bank_transfer","Bank Transfer"),
        ("cheque","Cheque"),
        ("other","Other"),
    ], default="bank_transfer")
    bank_name = models.CharField(max_length=120, blank=True)
    bank_account_name = models.CharField(max_length=150, blank=True)
    bank_account_number = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payment_vouchers_prepared")
    mda_approver_1 = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="payment_vouchers_mda_approved_1")
    mda_approver_2 = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="payment_vouchers_mda_approved_2")
    agd_approver_1 = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="payment_vouchers_agd_approved_1")
    agd_approver_2 = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="payment_vouchers_agd_approved_2")
    mda_approved_1_at = models.DateTimeField(null=True, blank=True)
    mda_approved_2_at = models.DateTimeField(null=True, blank=True)
    agd_approved_1_at = models.DateTimeField(null=True, blank=True)
    agd_approved_2_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="payment_vouchers_approved")
    authorized_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="payment_vouchers_authorized")
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    authorized_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    settlement_journal = models.OneToOneField("ledger.JournalEntry", on_delete=models.PROTECT, null=True, blank=True, related_name="ap_voucher_settlement")

    def __str__(self):
        """str."""
        return self.reference

    def clean(self):
        """clean."""
        if self.budget_line_id and self.organization_id and self.budget_line.organization_id != self.organization_id:
            raise ValidationError("Payment voucher budget line must belong to the selected ministry/organization.")
        expected = self.amount_excluding_tax + self.tax_vat_amount
        if self.amount_including_tax != expected:
            raise ValidationError("Amount including tax/VAT must equal amount excluding tax plus tax/VAT.")
        if self.gross_amount != self.amount_including_tax:
            raise ValidationError("Gross voucher amount must equal amount including tax/VAT.")
        if self.organization_id and self.organization.be_code == "00":
            raise ValidationError("BE 00 is the Central Payment Centre (Treasury); MDA vouchers must originate from BE 01-36.")

class PaymentDeduction(models.Model):
    """PaymentDeduction."""
    TYPES = [
        ("withholding_tax","Withholding Tax"),
        ("retention","Retention"),
        ("other","Other"),
    ]
    voucher = models.ForeignKey(PaymentVoucher, on_delete=models.CASCADE, related_name="deductions")
    deduction_type = models.CharField(max_length=30, choices=TYPES)
    description = models.CharField(max_length=150)
    amount = models.DecimalField(max_digits=18, decimal_places=2)

    def clean(self):
        """clean."""
        if self.amount < 0:
            raise ValidationError("Deduction amount cannot be negative.")
