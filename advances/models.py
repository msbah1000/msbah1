"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class AdvanceType(models.Model):
    """AdvanceType."""
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=150)
    default_retirement_days = models.PositiveIntegerField(default=14)
    requires_supporting_documents = models.BooleanField(default=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class StaffAdvance(models.Model):
    """StaffAdvance."""
    STATUS = [
        ("draft","Draft"),
        ("submitted","Submitted"),
        ("approved","Approved"),
        ("paid","Paid"),
        ("partially_retired","Partially Retired"),
        ("retired","Retired"),
        ("overdue","Overdue"),
        ("cancelled","Cancelled"),
        ("rejected","Rejected"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    advance_type = models.ForeignKey(AdvanceType, on_delete=models.PROTECT, related_name="advances")
    employee_name = models.CharField(max_length=200)
    employee_number = models.CharField(max_length=60, blank=True)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="staff_advances")
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    request_date = models.DateField()
    purpose = models.CharField(max_length=250)
    amount_requested = models.DecimalField(max_digits=20, decimal_places=2)
    amount_approved = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    amount_paid = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    amount_retired = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    retirement_due_date = models.DateField(null=True, blank=True)
    budget_line = models.ForeignKey("budget.BudgetLine", on_delete=models.PROTECT, related_name="staff_advances")
    commitment = models.ForeignKey("commitments.Commitment", on_delete=models.SET_NULL, null=True, blank=True, related_name="staff_advances")
    payment_voucher = models.ForeignKey("payables.PaymentVoucher", on_delete=models.SET_NULL, null=True, blank=True, related_name="staff_advances")
    status = models.CharField(max_length=30, choices=STATUS, default="draft")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="advances_requested")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="advances_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def outstanding_balance(self):
        """outstanding balance."""
        return max(self.amount_paid - self.amount_retired, Decimal("0.00"))

    def clean(self):
        """clean."""
        if self.amount_requested <= 0:
            raise ValidationError("Advance amount must be greater than zero.")
        if self.organization_id and self.budget_line_id and self.budget_line.organization_id != self.organization_id:
            raise ValidationError("Budget line does not belong to the selected organization.")
        if self.amount_approved < 0 or self.amount_paid < 0 or self.amount_retired < 0:
            raise ValidationError("Advance amounts cannot be negative.")

class AdvanceRetirement(models.Model):
    """AdvanceRetirement."""
    STATUS = [("draft","Draft"),("submitted","Submitted"),("approved","Approved"),("rejected","Rejected")]
    reference = models.CharField(max_length=50, unique=True)
    advance = models.ForeignKey(StaffAdvance, on_delete=models.PROTECT, related_name="retirements")
    retirement_date = models.DateField()
    amount_accounted_for = models.DecimalField(max_digits=20, decimal_places=2)
    cash_refund = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    excess_claim = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    remarks = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="advance_retirements_prepared")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="advance_retirements_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def total_retired_value(self):
        """total retired value."""
        return self.amount_accounted_for + self.cash_refund

    def clean(self):
        """clean."""
        if self.amount_accounted_for < 0 or self.cash_refund < 0 or self.excess_claim < 0:
            raise ValidationError("Retirement values cannot be negative.")
        if self.advance_id and self.total_retired_value > self.advance.outstanding_balance:
            raise ValidationError("Retirement exceeds the outstanding advance balance.")

class PettyCashFund(models.Model):
    """PettyCashFund."""
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=150)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="petty_cash_funds")
    custodian_name = models.CharField(max_length=180)
    authorized_float = models.DecimalField(max_digits=20, decimal_places=2)
    current_balance = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    bank_account = models.ForeignKey("treasury.GovernmentBankAccount", on_delete=models.PROTECT, null=True, blank=True, related_name="petty_cash_funds")
    active = models.BooleanField(default=True)

    def clean(self):
        """clean."""
        if self.authorized_float <= 0:
            raise ValidationError("Authorized float must be greater than zero.")

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class PettyCashTransaction(models.Model):
    """PettyCashTransaction."""
    TYPES = [("expense","Expense"),("replenishment","Replenishment"),("refund","Refund"),("adjustment","Adjustment")]
    reference = models.CharField(max_length=50, unique=True)
    fund = models.ForeignKey(PettyCashFund, on_delete=models.PROTECT, related_name="transactions")
    transaction_date = models.DateField()
    transaction_type = models.CharField(max_length=20, choices=TYPES)
    description = models.CharField(max_length=250)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    expense_account = models.ForeignKey("coa.Account", on_delete=models.PROTECT, null=True, blank=True, related_name="petty_cash_transactions")
    source_reference = models.CharField(max_length=100, blank=True)
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.amount <= 0:
            raise ValidationError("Petty cash transaction amount must be greater than zero.")
        if self.transaction_type == "expense" and self.fund_id and self.amount > self.fund.current_balance:
            raise ValidationError("Insufficient petty cash balance.")

class StaffClaim(models.Model):
    """StaffClaim."""
    STATUS = [
        ("draft","Draft"),
        ("submitted","Submitted"),
        ("approved","Approved"),
        ("paid","Paid"),
        ("rejected","Rejected"),
        ("cancelled","Cancelled"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    employee_name = models.CharField(max_length=200)
    employee_number = models.CharField(max_length=60, blank=True)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="staff_claims")
    claim_date = models.DateField()
    description = models.CharField(max_length=250)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    budget_line = models.ForeignKey("budget.BudgetLine", on_delete=models.PROTECT, related_name="staff_claims")
    related_advance = models.ForeignKey(StaffAdvance, on_delete=models.SET_NULL, null=True, blank=True, related_name="staff_claims")
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="staff_claims_submitted")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="staff_claims_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.amount <= 0:
            raise ValidationError("Claim amount must be greater than zero.")
        if self.organization_id and self.budget_line_id and self.budget_line.organization_id != self.organization_id:
            raise ValidationError("Budget line does not belong to selected organization.")
