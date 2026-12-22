"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class Taxpayer(models.Model):
    """Taxpayer."""
    TYPES = [("individual","Individual"),("company","Company"),("ngo","NGO"),("government","Government Entity"),("other","Other")]
    taxpayer_number = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=220)
    taxpayer_type = models.CharField(max_length=30, choices=TYPES)
    national_id = models.CharField(max_length=100, blank=True)
    registration_number = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    active = models.BooleanField(default=True)
    registered_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        """str."""
        return f"{self.taxpayer_number} - {self.name}"

class RevenueType(models.Model):
    """RevenueType."""
    CATEGORIES = [("income_tax","Income Tax"),("vat","VAT"),("corporate_tax","Corporate Tax"),("customs","Customs"),("excise","Excise"),("fees","Fees & Charges"),("licenses","Licenses"),("fines","Fines & Penalties"),("property","Property Related"),("other","Other")]
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=180)
    category = models.CharField(max_length=40, choices=CATEGORIES)
    revenue_account = models.ForeignKey("coa.Account", on_delete=models.PROTECT, related_name="revenue_admin_types")
    default_penalty_rate = models.DecimalField(max_digits=8, decimal_places=4, default=0)
    active = models.BooleanField(default=True)
    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class TaxDeclaration(models.Model):
    """TaxDeclaration."""
    STATUS = [("draft","Draft"),("submitted","Submitted"),("assessed","Assessed"),("closed","Closed")]
    reference = models.CharField(max_length=60, unique=True)
    taxpayer = models.ForeignKey(Taxpayer, on_delete=models.PROTECT, related_name="declarations")
    revenue_type = models.ForeignKey(RevenueType, on_delete=models.PROTECT, related_name="declarations")
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    period_label = models.CharField(max_length=50)
    declaration_date = models.DateField()
    declared_base = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    declared_tax = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

class TaxAssessment(models.Model):
    """TaxAssessment."""
    STATUS = [("draft","Draft"),("issued","Issued"),("partially_paid","Partially Paid"),("paid","Paid"),("overdue","Overdue"),("cancelled","Cancelled")]
    reference = models.CharField(max_length=60, unique=True)
    declaration = models.ForeignKey(TaxDeclaration, on_delete=models.SET_NULL, null=True, blank=True, related_name="assessments")
    taxpayer = models.ForeignKey(Taxpayer, on_delete=models.PROTECT, related_name="assessments")
    revenue_type = models.ForeignKey(RevenueType, on_delete=models.PROTECT, related_name="assessments")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="tax_assessments")
    assessment_date = models.DateField()
    due_date = models.DateField()
    principal_amount = models.DecimalField(max_digits=22, decimal_places=2)
    penalty_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    interest_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    total_due = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    amount_paid = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def outstanding_balance(self):
        """outstanding balance."""
        return max(self.total_due - self.amount_paid, Decimal("0.00"))

    def clean(self):
        """clean."""
        if self.total_due != self.principal_amount + self.penalty_amount + self.interest_amount:
            raise ValidationError("Total due must equal principal, penalty and interest.")

class RevenuePayment(models.Model):
    """RevenuePayment."""
    STATUS = [("received","Received"),("allocated","Allocated"),("reversed","Reversed")]
    reference = models.CharField(max_length=60, unique=True)
    taxpayer = models.ForeignKey(Taxpayer, on_delete=models.PROTECT, related_name="payments")
    bank_account = models.ForeignKey("treasury.GovernmentBankAccount", on_delete=models.PROTECT, related_name="revenue_admin_payments")
    payment_date = models.DateField()
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    payment_method = models.CharField(max_length=30, choices=[("cash","Cash"),("bank","Bank"),("mobile_money","Mobile Money"),("card","Card"),("other","Other")], default="bank")
    external_reference = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="received")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

class PaymentAllocation(models.Model):
    """PaymentAllocation."""
    payment = models.ForeignKey(RevenuePayment, on_delete=models.CASCADE, related_name="allocations")
    assessment = models.ForeignKey(TaxAssessment, on_delete=models.PROTECT, related_name="payment_allocations")
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    class Meta:
        """Meta."""
        unique_together = ("payment","assessment")

class RevenueArrear(models.Model):
    """RevenueArrear."""
    STATUS = [("open","Open"),("under_recovery","Under Recovery"),("settled","Settled"),("written_off","Written Off")]
    assessment = models.OneToOneField(TaxAssessment, on_delete=models.CASCADE, related_name="arrear")
    arrear_date = models.DateField()
    outstanding_amount = models.DecimalField(max_digits=22, decimal_places=2)
    aging_days = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="open")
    recovery_notes = models.TextField(blank=True)

class RevenueRefund(models.Model):
    """RevenueRefund."""
    STATUS = [("draft","Draft"),("submitted","Submitted"),("approved","Approved"),("paid","Paid"),("rejected","Rejected")]
    reference = models.CharField(max_length=60, unique=True)
    taxpayer = models.ForeignKey(Taxpayer, on_delete=models.PROTECT, related_name="refunds")
    revenue_type = models.ForeignKey(RevenueType, on_delete=models.PROTECT)
    reason = models.TextField()
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="revenue_refunds_requested")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="revenue_refunds_approved")
    created_at = models.DateTimeField(auto_now_add=True)

class RevenueExemption(models.Model):
    """RevenueExemption."""
    STATUS = [("draft","Draft"),("approved","Approved"),("expired","Expired"),("revoked","Revoked")]
    reference = models.CharField(max_length=60, unique=True)
    taxpayer = models.ForeignKey(Taxpayer, on_delete=models.PROTECT, related_name="exemptions")
    revenue_type = models.ForeignKey(RevenueType, on_delete=models.PROTECT)
    percentage_exempt = models.DecimalField(max_digits=5, decimal_places=2, default=100)
    valid_from = models.DateField()
    valid_to = models.DateField()
    legal_basis = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def clean(self):
        """clean."""
        if self.valid_to < self.valid_from:
            raise ValidationError("Exemption end date cannot be before start date.")
        if self.percentage_exempt < 0 or self.percentage_exempt > 100:
            raise ValidationError("Exemption percentage must be between 0 and 100.")

class CustomsEntry(models.Model):
    """CustomsEntry."""
    STATUS = [("declared","Declared"),("assessed","Assessed"),("paid","Paid"),("released","Released"),("cancelled","Cancelled")]
    reference = models.CharField(max_length=60, unique=True)
    taxpayer = models.ForeignKey(Taxpayer, on_delete=models.PROTECT, related_name="customs_entries")
    declaration_number = models.CharField(max_length=100, unique=True)
    entry_date = models.DateField()
    customs_value = models.DecimalField(max_digits=22, decimal_places=2)
    duty_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    vat_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    excise_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    other_charges = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    total_due = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    amount_paid = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="declared")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    def clean(self):
        """clean."""
        if self.total_due != self.duty_amount + self.vat_amount + self.excise_amount + self.other_charges:
            raise ValidationError("Customs total due must equal duty, VAT, excise and other charges.")

class NonTaxRevenueBill(models.Model):
    """NonTaxRevenueBill."""
    STATUS = [("draft","Draft"),("issued","Issued"),("partially_paid","Partially Paid"),("paid","Paid"),("cancelled","Cancelled")]
    reference = models.CharField(max_length=60, unique=True)
    payer_name = models.CharField(max_length=220)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="non_tax_bills")
    revenue_type = models.ForeignKey(RevenueType, on_delete=models.PROTECT)
    description = models.CharField(max_length=250)
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    amount_paid = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    issue_date = models.DateField()
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    @property
    def outstanding_balance(self):
        """outstanding balance."""
        return max(self.amount - self.amount_paid, Decimal("0.00"))

class RevenueForecast(models.Model):
    """RevenueForecast."""
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT, related_name="revenue_admin_forecasts")
    revenue_type = models.ForeignKey(RevenueType, on_delete=models.PROTECT, related_name="forecasts")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="revenue_forecasts")
    forecast_amount = models.DecimalField(max_digits=24, decimal_places=2)
    revised_amount = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    assumptions = models.TextField(blank=True)
    class Meta:
        """Meta."""
        unique_together = ("fiscal_year","revenue_type","organization")

class RevenueBankReconciliation(models.Model):
    """RevenueBankReconciliation."""
    STATUS = [("draft","Draft"),("matched","Matched"),("exception","Exception"),("closed","Closed")]
    reference = models.CharField(max_length=60, unique=True)
    bank_account = models.ForeignKey("treasury.GovernmentBankAccount", on_delete=models.PROTECT, related_name="revenue_reconciliations")
    statement_date = models.DateField()
    bank_amount = models.DecimalField(max_digits=24, decimal_places=2)
    system_amount = models.DecimalField(max_digits=24, decimal_places=2)
    difference = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    notes = models.TextField(blank=True)
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    def clean(self):
        """clean."""
        if self.difference != self.bank_amount - self.system_amount:
            raise ValidationError("Difference must equal bank amount less system amount.")
