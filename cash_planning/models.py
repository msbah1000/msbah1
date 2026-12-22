"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class CashPlan(models.Model):
    """CashPlan."""
    STATUS = [
        ("draft","Draft"),
        ("submitted","Submitted"),
        ("reviewed","Reviewed"),
        ("approved","Approved"),
        ("closed","Closed"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT, related_name="cash_plans")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="cash_plans")
    quarter = models.PositiveSmallIntegerField(choices=[(1,"Q1"),(2,"Q2"),(3,"Q3"),(4,"Q4")])
    planned_recurrent = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    planned_development = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    planned_payroll = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    planned_debt_service = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    planned_other = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    total_required = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    justification = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cash_plans_prepared")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="cash_plans_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        unique_together = ("fiscal_year","organization","quarter")

    def clean(self):
        """clean."""
        expected = (
            self.planned_recurrent + self.planned_development + self.planned_payroll +
            self.planned_debt_service + self.planned_other
        )
        if self.total_required != expected:
            raise ValidationError("Total required must equal the sum of all cash plan components.")

    def __str__(self):
        """str."""
        return self.reference

class CashPlanMonth(models.Model):
    """CashPlanMonth."""
    cash_plan = models.ForeignKey(CashPlan, on_delete=models.CASCADE, related_name="months")
    month_number = models.PositiveSmallIntegerField()
    amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    notes = models.CharField(max_length=200, blank=True)

    class Meta:
        """Meta."""
        unique_together = ("cash_plan","month_number")
        ordering = ["month_number"]

class TreasuryCashForecast(models.Model):
    """TreasuryCashForecast."""
    STATUS = [("draft","Draft"),("approved","Approved"),("locked","Locked")]
    reference = models.CharField(max_length=50, unique=True)
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT, related_name="treasury_forecasts")
    period = models.ForeignKey("ledger.AccountingPeriod", on_delete=models.PROTECT, related_name="treasury_forecasts")
    opening_cash = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    expected_revenue = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    expected_grants = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    expected_borrowing = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    other_inflows = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    payroll_outflows = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    procurement_outflows = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    debt_service_outflows = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    other_outflows = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    closing_cash = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    minimum_cash_buffer = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cash_forecasts_prepared")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="cash_forecasts_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def projected_inflows(self):
        """projected inflows."""
        return self.expected_revenue + self.expected_grants + self.expected_borrowing + self.other_inflows

    @property
    def projected_outflows(self):
        """projected outflows."""
        return self.payroll_outflows + self.procurement_outflows + self.debt_service_outflows + self.other_outflows

    @property
    def liquidity_gap(self):
        """liquidity gap."""
        return self.closing_cash - self.minimum_cash_buffer

    def clean(self):
        """clean."""
        expected = self.opening_cash + self.projected_inflows - self.projected_outflows
        if self.closing_cash != expected:
            raise ValidationError("Closing cash must equal opening cash plus inflows less outflows.")

class CashWarrant(models.Model):
    """CashWarrant."""
    STATUS = [
        ("draft","Draft"),
        ("submitted","Submitted"),
        ("approved","Approved"),
        ("released","Released"),
        ("cancelled","Cancelled"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="cash_warrants")
    quarter = models.PositiveSmallIntegerField(choices=[(1,"Q1"),(2,"Q2"),(3,"Q3"),(4,"Q4")])
    cash_plan = models.ForeignKey(CashPlan, on_delete=models.PROTECT, related_name="warrants")
    amount_requested = models.DecimalField(max_digits=22, decimal_places=2)
    amount_approved = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    amount_released = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    purpose = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cash_warrants_requested")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="cash_warrants_approved")
    approved_at = models.DateTimeField(null=True, blank=True)
    released_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def unreleased_balance(self):
        """unreleased balance."""
        return max(self.amount_approved - self.amount_released, Decimal("0.00"))

    def clean(self):
        """clean."""
        if self.amount_requested <= 0:
            raise ValidationError("Warrant amount must be greater than zero.")
        if self.amount_requested > self.cash_plan.total_required:
            raise ValidationError("Warrant request exceeds approved cash plan requirement.")

class MonthlyRelease(models.Model):
    """MonthlyRelease."""
    STATUS = [("draft","Draft"),("approved","Approved"),("released","Released"),("cancelled","Cancelled")]
    reference = models.CharField(max_length=50, unique=True)
    warrant = models.ForeignKey(CashWarrant, on_delete=models.PROTECT, related_name="monthly_releases")
    month_number = models.PositiveSmallIntegerField()
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    release_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="monthly_releases_approved")
    released_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="monthly_releases_released")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        unique_together = ("warrant","month_number")

    def clean(self):
        """clean."""
        if self.amount <= 0:
            raise ValidationError("Monthly release amount must be greater than zero.")
        if self.warrant_id and self.amount > self.warrant.unreleased_balance:
            raise ValidationError("Release exceeds warrant unreleased balance.")

class ReleaseAllocation(models.Model):
    """ReleaseAllocation."""
    monthly_release = models.ForeignKey(MonthlyRelease, on_delete=models.CASCADE, related_name="allocations")
    budget_line = models.ForeignKey("budget.BudgetLine", on_delete=models.PROTECT, related_name="cash_release_allocations")
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    amount_committed = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    amount_spent = models.DecimalField(max_digits=22, decimal_places=2, default=0)

    @property
    def available_for_commitment(self):
        """available for commitment."""
        return max(self.amount - self.amount_committed - self.amount_spent, Decimal("0.00"))

class TSAAllocationDecision(models.Model):
    """TSAAllocationDecision."""
    STATUS = [("draft","Draft"),("approved","Approved"),("implemented","Implemented")]
    reference = models.CharField(max_length=50, unique=True)
    forecast = models.ForeignKey(TreasuryCashForecast, on_delete=models.PROTECT, related_name="allocation_decisions")
    decision_date = models.DateField()
    available_cash = models.DecimalField(max_digits=24, decimal_places=2)
    protected_payroll = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    protected_debt_service = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    discretionary_cash = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="tsa_decisions_prepared")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="tsa_decisions_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        total = self.protected_payroll + self.protected_debt_service + self.discretionary_cash
        if total > self.available_cash:
            raise ValidationError("Cash allocation decision exceeds available Treasury cash.")
