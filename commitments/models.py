"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

ACTIVE_RESERVATION_STATUSES = ("approved", "partially_liquidated")

class Commitment(models.Model):
    """Commitment."""
    STATUS = [
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("approved", "Approved"),
        ("partially_liquidated", "Partially Liquidated"),
        ("liquidated", "Liquidated"),
        ("cancelled", "Cancelled"),
        ("rejected", "Rejected"),
    ]
    TYPES = [
        ("purchase", "Purchase Commitment"),
        ("contract", "Contract Commitment"),
        ("travel", "Travel Commitment"),
        ("service", "Service Commitment"),
        ("works", "Works Commitment"),
        ("other", "Other"),
    ]

    reference = models.CharField(max_length=50, unique=True)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    budget_line = models.ForeignKey("budget.BudgetLine", on_delete=models.PROTECT, related_name="commitments")
    commitment_type = models.CharField(max_length=20, choices=TYPES, default="purchase")
    description = models.CharField(max_length=250)
    beneficiary = models.CharField(max_length=200, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    liquidated_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    status = models.CharField(max_length=30, choices=STATUS, default="draft")
    source_reference = models.CharField(max_length=80, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="commitments_created")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="commitments_approved")
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Meta."""
        ordering = ["-created_at"]

    def __str__(self):
        """str."""
        return self.reference

    @property
    def outstanding_amount(self):
        """outstanding amount."""
        return max(self.amount - self.liquidated_amount, Decimal("0.00"))

    def clean(self):
        """clean."""
        if self.amount <= 0:
            raise ValidationError("Commitment amount must be greater than zero.")
        if self.organization_id and self.budget_line_id and self.budget_line.organization_id != self.organization_id:
            raise ValidationError("Budget line does not belong to the selected organization.")
        if self.fiscal_year_id and self.budget_line_id and self.budget_line.version.fiscal_year_id != self.fiscal_year_id:
            raise ValidationError("Budget line does not belong to the selected fiscal year.")

class CommitmentAmendment(models.Model):
    """CommitmentAmendment."""
    STATUS = [
        ("draft","Draft"),
        ("submitted","Submitted"),
        ("approved","Approved"),
        ("rejected","Rejected"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    commitment = models.ForeignKey(Commitment, on_delete=models.PROTECT, related_name="amendments")
    previous_amount = models.DecimalField(max_digits=18, decimal_places=2)
    revised_amount = models.DecimalField(max_digits=18, decimal_places=2)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="commitment_amendments_requested")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="commitment_amendments_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.revised_amount <= 0:
            raise ValidationError("Revised amount must be greater than zero.")

class CommitmentLiquidation(models.Model):
    """CommitmentLiquidation."""
    reference = models.CharField(max_length=50, unique=True)
    commitment = models.ForeignKey(Commitment, on_delete=models.PROTECT, related_name="liquidations")
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    source_module = models.CharField(max_length=50, default="manual")
    source_reference = models.CharField(max_length=80, blank=True)
    remarks = models.TextField(blank=True)
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    processed_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.amount <= 0:
            raise ValidationError("Liquidation amount must be greater than zero.")
        if self.commitment_id and self.amount > self.commitment.outstanding_amount:
            raise ValidationError("Liquidation exceeds outstanding commitment amount.")

class BudgetControlLog(models.Model):
    """BudgetControlLog."""
    RESULT = [("passed","Passed"),("failed","Failed")]
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    budget_line = models.ForeignKey("budget.BudgetLine", on_delete=models.PROTECT)
    transaction_type = models.CharField(max_length=50)
    transaction_reference = models.CharField(max_length=80, blank=True)
    requested_amount = models.DecimalField(max_digits=18, decimal_places=2)
    available_budget = models.DecimalField(max_digits=18, decimal_places=2)
    result = models.CharField(max_length=10, choices=RESULT)
    message = models.CharField(max_length=250, blank=True)
    checked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    checked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        ordering = ["-checked_at"]
