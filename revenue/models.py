"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class RevenueCategory(models.Model):
    """RevenueCategory."""
    TYPES = [
        ("tax","Tax"),
        ("fee","Fee"),
        ("license","License"),
        ("permit","Permit"),
        ("fine","Fine"),
        ("service_charge","Service Charge"),
        ("grant","Grant"),
        ("dividend","Dividend"),
        ("property_income","Property Income"),
        ("other","Other"),
    ]
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=180)
    category_type = models.CharField(max_length=30, choices=TYPES)
    revenue_account = models.ForeignKey("coa.Account", on_delete=models.PROTECT, related_name="revenue_categories")
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class RevenueSource(models.Model):
    """RevenueSource."""
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=180)
    category = models.ForeignKey(RevenueCategory, on_delete=models.PROTECT, related_name="sources")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    default_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class Payer(models.Model):
    """Payer."""
    payer_code = models.CharField(max_length=50, unique=True)
    payer_type = models.CharField(max_length=20, choices=[
        ("individual","Individual"),
        ("business","Business"),
        ("government","Government Entity"),
        ("other","Other"),
    ], default="individual")
    name = models.CharField(max_length=200)
    tax_id = models.CharField(max_length=80, blank=True)
    national_id = models.CharField(max_length=80, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)

    def __str__(self):
        """str."""
        return f"{self.payer_code} - {self.name}"

class RevenueAssessment(models.Model):
    """RevenueAssessment."""
    STATUS = [
        ("draft","Draft"),
        ("issued","Issued"),
        ("partially_paid","Partially Paid"),
        ("paid","Paid"),
        ("cancelled","Cancelled"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    payer = models.ForeignKey(Payer, on_delete=models.PROTECT, related_name="assessments")
    revenue_source = models.ForeignKey(RevenueSource, on_delete=models.PROTECT, related_name="assessments")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    assessment_date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    description = models.CharField(max_length=250)
    amount_due = models.DecimalField(max_digits=18, decimal_places=2)
    amount_paid = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="revenue_assessments_created")
    created_at = models.DateTimeField(auto_now_add=True)
    recognition_journal = models.OneToOneField("ledger.JournalEntry", on_delete=models.PROTECT, null=True, blank=True, related_name="revenue_assessment_recognition")

    @property
    def outstanding_amount(self):
        """outstanding amount."""
        return max(self.amount_due - self.amount_paid, Decimal("0.00"))

    def clean(self):
        """clean."""
        if self.amount_due <= 0:
            raise ValidationError("Assessment amount must be greater than zero.")
        if self.revenue_source_id and self.organization_id and self.revenue_source.organization_id != self.organization_id:
            raise ValidationError("Revenue source does not belong to the selected organization.")

    def __str__(self):
        """str."""
        return self.reference

class RevenueCollection(models.Model):
    """RevenueCollection."""
    PAYMENT_METHODS = [
        ("cash","Cash"),
        ("bank","Bank"),
        ("card","Card"),
        ("mobile_money","Mobile Money"),
        ("online","Online"),
        ("other","Other"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    assessment = models.ForeignKey(RevenueAssessment, on_delete=models.PROTECT, related_name="collections")
    collection_date = models.DateField()
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    external_reference = models.CharField(max_length=120, blank=True)
    collection_point = models.CharField(max_length=120, blank=True)
    collected_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="revenue_collections")
    bank_account = models.ForeignKey("treasury.GovernmentBankAccount", on_delete=models.PROTECT, null=True, blank=True, related_name="revenue_collections")
    posted_to_ledger = models.BooleanField(default=False)
    settlement_journal = models.OneToOneField("ledger.JournalEntry", on_delete=models.PROTECT, null=True, blank=True, related_name="revenue_collection_settlement")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.amount <= 0:
            raise ValidationError("Collection amount must be greater than zero.")
        if self.assessment_id and self.amount > self.assessment.outstanding_amount:
            raise ValidationError("Collection exceeds outstanding assessment amount.")

    def __str__(self):
        """str."""
        return self.reference

class RevenueReceipt(models.Model):
    """RevenueReceipt."""
    receipt_number = models.CharField(max_length=50, unique=True)
    collection = models.OneToOneField(RevenueCollection, on_delete=models.PROTECT, related_name="receipt")
    payer_name = models.CharField(max_length=200)
    revenue_description = models.CharField(max_length=250)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    issued_at = models.DateTimeField(auto_now_add=True)
    verification_code = models.CharField(max_length=64, unique=True)

    def __str__(self):
        """str."""
        return self.receipt_number

class RevenueDeposit(models.Model):
    """RevenueDeposit."""
    STATUS = [("draft","Draft"),("deposited","Deposited"),("reconciled","Reconciled")]
    reference = models.CharField(max_length=50, unique=True)
    bank_account = models.ForeignKey("treasury.GovernmentBankAccount", on_delete=models.PROTECT, related_name="revenue_deposits")
    deposit_date = models.DateField()
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    bank_reference = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="revenue_deposits_prepared")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """str."""
        return self.reference

class RevenueDepositItem(models.Model):
    """RevenueDepositItem."""
    deposit = models.ForeignKey(RevenueDeposit, on_delete=models.CASCADE, related_name="items")
    collection = models.OneToOneField(RevenueCollection, on_delete=models.PROTECT, related_name="deposit_item")
    amount = models.DecimalField(max_digits=18, decimal_places=2)

    def clean(self):
        """clean."""
        if self.collection_id and self.amount != self.collection.amount:
            raise ValidationError("Deposit item amount must equal collection amount.")

class RevenueReconciliation(models.Model):
    """RevenueReconciliation."""
    STATUS = [("draft","Draft"),("reviewed","Reviewed"),("approved","Approved")]
    reference = models.CharField(max_length=50, unique=True)
    deposit = models.OneToOneField(RevenueDeposit, on_delete=models.PROTECT, related_name="reconciliation")
    bank_statement = models.ForeignKey("treasury.BankStatement", on_delete=models.PROTECT, related_name="revenue_reconciliations")
    expected_amount = models.DecimalField(max_digits=20, decimal_places=2)
    banked_amount = models.DecimalField(max_digits=20, decimal_places=2)
    difference = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="revenue_reconciliations_prepared")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="revenue_reconciliations_reviewed")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="revenue_reconciliations_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        expected_diff = self.banked_amount - self.expected_amount
        if self.difference != expected_diff:
            raise ValidationError("Difference must equal banked amount minus expected amount.")

    def __str__(self):
        """str."""
        return self.reference
