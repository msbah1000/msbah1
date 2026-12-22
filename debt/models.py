"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class Creditor(models.Model):
    """Creditor."""
    TYPES = [
        ("bilateral","Bilateral"),
        ("multilateral","Multilateral"),
        ("commercial","Commercial"),
        ("domestic","Domestic"),
        ("other","Other"),
    ]
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=180)
    creditor_type = models.CharField(max_length=30, choices=TYPES)
    country = models.CharField(max_length=100, blank=True)
    contact_name = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class LoanAgreement(models.Model):
    """LoanAgreement."""
    STATUS = [
        ("draft","Draft"),
        ("active","Active"),
        ("fully_disbursed","Fully Disbursed"),
        ("repaying","Repaying"),
        ("closed","Closed"),
        ("cancelled","Cancelled"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    agreement_number = models.CharField(max_length=100, blank=True)
    creditor = models.ForeignKey(Creditor, on_delete=models.PROTECT, related_name="loans")
    borrower = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="debt_loans")
    project = models.ForeignKey("projects.Project", on_delete=models.SET_NULL, null=True, blank=True, related_name="loan_agreements")
    currency = models.CharField(max_length=10, default="GMD")
    principal_amount = models.DecimalField(max_digits=22, decimal_places=2)
    interest_rate = models.DecimalField(max_digits=8, decimal_places=4, default=0)
    signing_date = models.DateField(null=True, blank=True)
    effective_date = models.DateField(null=True, blank=True)
    first_payment_date = models.DateField(null=True, blank=True)
    maturity_date = models.DateField(null=True, blank=True)
    grace_period_months = models.PositiveIntegerField(default=0)
    payment_frequency_months = models.PositiveIntegerField(default=6)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    terms = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="loan_agreements_created")
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def disbursed_total(self):
        """disbursed total."""
        return sum((x.amount for x in self.disbursements.filter(status="received")), Decimal("0.00"))

    @property
    def principal_repaid_total(self):
        """principal repaid total."""
        return sum((x.principal_paid for x in self.debt_service_payments.all()), Decimal("0.00"))

    @property
    def outstanding_principal(self):
        """outstanding principal."""
        return max(self.disbursed_total - self.principal_repaid_total, Decimal("0.00"))

    def clean(self):
        """clean."""
        if self.principal_amount <= 0:
            raise ValidationError("Principal amount must be greater than zero.")
        if self.maturity_date and self.effective_date and self.maturity_date <= self.effective_date:
            raise ValidationError("Maturity date must be after effective date.")
        if self.interest_rate < 0:
            raise ValidationError("Interest rate cannot be negative.")

    def __str__(self):
        """str."""
        return self.reference

class DebtDisbursement(models.Model):
    """DebtDisbursement."""
    STATUS = [("expected","Expected"),("received","Received"),("cancelled","Cancelled")]
    reference = models.CharField(max_length=50, unique=True)
    loan = models.ForeignKey(LoanAgreement, on_delete=models.PROTECT, related_name="disbursements")
    bank_account = models.ForeignKey("treasury.GovernmentBankAccount", on_delete=models.PROTECT, related_name="debt_disbursements")
    expected_date = models.DateField(null=True, blank=True)
    received_date = models.DateField(null=True, blank=True)
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    exchange_rate = models.DecimalField(max_digits=18, decimal_places=6, default=1)
    local_currency_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    external_reference = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="expected")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.amount <= 0:
            raise ValidationError("Disbursement amount must be greater than zero.")
        if self.exchange_rate <= 0:
            raise ValidationError("Exchange rate must be greater than zero.")

class DebtServiceSchedule(models.Model):
    """DebtServiceSchedule."""
    STATUS = [("scheduled","Scheduled"),("partially_paid","Partially Paid"),("paid","Paid"),("overdue","Overdue")]
    loan = models.ForeignKey(LoanAgreement, on_delete=models.PROTECT, related_name="service_schedule")
    due_date = models.DateField()
    opening_principal = models.DecimalField(max_digits=22, decimal_places=2)
    principal_due = models.DecimalField(max_digits=22, decimal_places=2)
    interest_due = models.DecimalField(max_digits=22, decimal_places=2)
    fees_due = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    principal_paid = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    interest_paid = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    fees_paid = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="scheduled")

    class Meta:
        """Meta."""
        ordering = ["due_date"]

    @property
    def total_due(self):
        """total due."""
        return self.principal_due + self.interest_due + self.fees_due

    @property
    def total_paid(self):
        """total paid."""
        return self.principal_paid + self.interest_paid + self.fees_paid

    @property
    def outstanding_amount(self):
        """outstanding amount."""
        return max(self.total_due - self.total_paid, Decimal("0.00"))

class DebtServicePayment(models.Model):
    """DebtServicePayment."""
    reference = models.CharField(max_length=50, unique=True)
    loan = models.ForeignKey(LoanAgreement, on_delete=models.PROTECT, related_name="debt_service_payments")
    schedule = models.ForeignKey(DebtServiceSchedule, on_delete=models.PROTECT, related_name="payments")
    payment_date = models.DateField()
    treasury_bank_account = models.ForeignKey("treasury.GovernmentBankAccount", on_delete=models.PROTECT, related_name="debt_service_payments")
    principal_paid = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    interest_paid = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    fees_paid = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    payment_reference = models.CharField(max_length=120)
    posted_to_ledger = models.BooleanField(default=False)
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def total_payment(self):
        """total payment."""
        return self.principal_paid + self.interest_paid + self.fees_paid

    def clean(self):
        """clean."""
        if self.total_payment <= 0:
            raise ValidationError("Debt service payment must be greater than zero.")
        if self.total_payment > self.schedule.outstanding_amount:
            raise ValidationError("Debt service payment exceeds schedule outstanding amount.")

class GovernmentGuarantee(models.Model):
    """GovernmentGuarantee."""
    STATUS = [("active","Active"),("called","Called"),("expired","Expired"),("released","Released")]
    reference = models.CharField(max_length=50, unique=True)
    beneficiary = models.CharField(max_length=200)
    guaranteed_entity = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="government_guarantees")
    creditor = models.ForeignKey(Creditor, on_delete=models.PROTECT, related_name="guarantees")
    currency = models.CharField(max_length=10, default="GMD")
    guaranteed_amount = models.DecimalField(max_digits=22, decimal_places=2)
    issue_date = models.DateField()
    expiry_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="active")
    terms = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.guaranteed_amount <= 0:
            raise ValidationError("Guaranteed amount must be greater than zero.")
        if self.expiry_date and self.expiry_date < self.issue_date:
            raise ValidationError("Guarantee expiry date cannot be before issue date.")
