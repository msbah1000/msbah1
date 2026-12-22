"""Module: models."""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class Customer(models.Model):
    """Class: Customer."""
    TYPES=[
        ("individual","Individual"),("business","Business"),
        ("government","Government Entity"),("employee","Employee"),("other","Other")
    ]
    code=models.CharField(max_length=50,unique=True)
    name=models.CharField(max_length=200)
    customer_type=models.CharField(max_length=20,choices=TYPES,default="business")
    tax_id=models.CharField(max_length=80,blank=True)
    national_id=models.CharField(max_length=80,blank=True)
    phone=models.CharField(max_length=50,blank=True)
    email=models.EmailField(blank=True)
    address=models.TextField(blank=True)
    active=models.BooleanField(default=True)
    """Handle str."""
    def __str__(self): return f"{self.code} - {self.name}"

class ReceivableInvoice(models.Model):
    """Class: ReceivableInvoice."""
    STATUS=[
        ("draft","Draft"),("submitted","Submitted"),("approved","Approved"),
        ("partially_paid","Partially Paid"),("paid","Paid"),
        ("cancelled","Cancelled"),("written_off","Written Off")
    ]
    reference=models.CharField(max_length=60,unique=True)
    organization=models.ForeignKey("organizations.OrganizationUnit",on_delete=models.PROTECT,related_name="ar_invoices")
    customer=models.ForeignKey(Customer,on_delete=models.PROTECT,related_name="invoices")
    invoice_date=models.DateField()
    due_date=models.DateField()
    description=models.CharField(max_length=300)
    revenue_account=models.ForeignKey("coa.Account",on_delete=models.PROTECT,related_name="ar_revenue_invoices")
    amount_excluding_tax=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    tax_vat_amount=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    total_amount=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    amount_paid=models.DecimalField(max_digits=22,decimal_places=2,default=0)
    status=models.CharField(max_length=20,choices=STATUS,default="draft")
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="ar_invoices_created")
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name="ar_invoices_approved")
    recognition_journal=models.OneToOneField("ledger.JournalEntry",on_delete=models.PROTECT,null=True,blank=True,related_name="ar_invoice_recognition")
    created_at=models.DateTimeField(auto_now_add=True)
    approved_at=models.DateTimeField(null=True,blank=True)

    @property
    def outstanding_amount(self):
        """Handle outstanding amount."""
        return max(self.total_amount-self.amount_paid,Decimal("0.00"))

    def clean(self):
        """Handle clean."""
        if self.due_date < self.invoice_date:
            raise ValidationError("Due date cannot be before invoice date.")
        if self.total_amount != self.amount_excluding_tax+self.tax_vat_amount:
            raise ValidationError("Total amount must equal amount excluding tax/VAT plus tax/VAT.")
        if self.total_amount <= 0:
            raise ValidationError("Receivable amount must be greater than zero.")

    """Handle str."""
    def __str__(self): return self.reference

class ReceivableReceipt(models.Model):
    """Class: ReceivableReceipt."""
    METHODS=[
        ("bank","Bank"),("cash","Cash"),("card","Card"),
        ("mobile_money","Mobile Money"),("online","Online"),("other","Other")
    ]
    reference=models.CharField(max_length=60,unique=True)
    organization=models.ForeignKey("organizations.OrganizationUnit",on_delete=models.PROTECT,related_name="ar_receipts")
    customer=models.ForeignKey(Customer,on_delete=models.PROTECT,related_name="receipts")
    receipt_date=models.DateField()
    amount=models.DecimalField(max_digits=22,decimal_places=2)
    payment_method=models.CharField(max_length=20,choices=METHODS,default="bank")
    external_reference=models.CharField(max_length=120,blank=True)
    bank_account=models.ForeignKey("treasury.GovernmentBankAccount",on_delete=models.PROTECT,null=True,blank=True,related_name="ar_receipts")
    received_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="ar_receipts_received")
    settlement_journal=models.OneToOneField("ledger.JournalEntry",on_delete=models.PROTECT,null=True,blank=True,related_name="ar_receipt_settlement")
    created_at=models.DateTimeField(auto_now_add=True)

    def clean(self):
        """Handle clean."""
        if self.amount <= 0:
            raise ValidationError("Receipt amount must be greater than zero.")

    """Handle str."""
    def __str__(self): return self.reference

class ReceiptAllocation(models.Model):
    """Class: ReceiptAllocation."""
    receipt=models.ForeignKey(ReceivableReceipt,on_delete=models.CASCADE,related_name="allocations")
    invoice=models.ForeignKey(ReceivableInvoice,on_delete=models.PROTECT,related_name="allocations")
    amount=models.DecimalField(max_digits=22,decimal_places=2)
    allocated_at=models.DateTimeField(auto_now_add=True)

    def clean(self):
        """Handle clean."""
        if self.receipt.customer_id != self.invoice.customer_id:
            raise ValidationError("Receipt and invoice must belong to the same customer.")
        if self.receipt.organization_id != self.invoice.organization_id:
            raise ValidationError("Receipt and invoice must belong to the same Business Entity.")
        if self.amount <= 0:
            raise ValidationError("Allocation must be greater than zero.")
        if self.amount > self.invoice.outstanding_amount:
            raise ValidationError("Allocation exceeds invoice outstanding amount.")

class ARCreditNote(models.Model):
    """Class: ARCreditNote."""
    STATUS=[("draft","Draft"),("approved","Approved"),("posted","Posted"),("cancelled","Cancelled")]
    reference=models.CharField(max_length=60,unique=True)
    organization=models.ForeignKey("organizations.OrganizationUnit",on_delete=models.PROTECT,related_name="ar_credit_notes")
    invoice=models.ForeignKey(ReceivableInvoice,on_delete=models.PROTECT,related_name="credit_notes")
    date=models.DateField()
    reason=models.TextField()
    amount=models.DecimalField(max_digits=22,decimal_places=2)
    status=models.CharField(max_length=20,choices=STATUS,default="draft")
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    journal=models.OneToOneField("ledger.JournalEntry",on_delete=models.PROTECT,null=True,blank=True,related_name="ar_credit_note")

class BadDebtWriteOff(models.Model):
    """Class: BadDebtWriteOff."""
    STATUS=[("draft","Draft"),("approved","Approved"),("posted","Posted")]
    reference=models.CharField(max_length=60,unique=True)
    organization=models.ForeignKey("organizations.OrganizationUnit",on_delete=models.PROTECT,related_name="ar_writeoffs")
    invoice=models.ForeignKey(ReceivableInvoice,on_delete=models.PROTECT,related_name="writeoffs")
    date=models.DateField()
    reason=models.TextField()
    amount=models.DecimalField(max_digits=22,decimal_places=2)
    status=models.CharField(max_length=20,choices=STATUS,default="draft")
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True)
