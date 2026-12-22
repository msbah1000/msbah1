"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class PensionScheme(models.Model):
    """PensionScheme."""
    TYPES = [
        ("defined_benefit","Defined Benefit"),
        ("defined_contribution","Defined Contribution"),
        ("hybrid","Hybrid"),
        ("gratuity_only","Gratuity Only"),
    ]
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=180)
    scheme_type = models.CharField(max_length=30, choices=TYPES)
    employee_rate = models.DecimalField(max_digits=8, decimal_places=4, default=0)
    employer_rate = models.DecimalField(max_digits=8, decimal_places=4, default=0)
    accrual_rate = models.DecimalField(max_digits=8, decimal_places=4, default=0)
    minimum_service_years = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    retirement_age = models.PositiveIntegerField(default=60)
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class PensionMember(models.Model):
    """PensionMember."""
    STATUS = [("active","Active"),("deferred","Deferred"),("retired","Retired"),("deceased","Deceased"),("closed","Closed")]
    employee = models.OneToOneField("payroll.Employee", on_delete=models.PROTECT, related_name="pension_member")
    scheme = models.ForeignKey(PensionScheme, on_delete=models.PROTECT, related_name="members")
    membership_number = models.CharField(max_length=60, unique=True)
    join_date = models.DateField()
    pensionable_salary = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    employee_contributions = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    employer_contributions = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="active")

    @property
    def total_contributions(self):
        """total contributions."""
        return self.employee_contributions + self.employer_contributions

class ContributionRecord(models.Model):
    """ContributionRecord."""
    member = models.ForeignKey(PensionMember, on_delete=models.CASCADE, related_name="contributions")
    payroll_run = models.ForeignKey("payroll.PayrollRun", on_delete=models.PROTECT, null=True, blank=True, related_name="pension_contributions")
    contribution_date = models.DateField()
    pensionable_earnings = models.DecimalField(max_digits=18, decimal_places=2)
    employee_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    employer_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    posted = models.BooleanField(default=False)

class RetirementCase(models.Model):
    """RetirementCase."""
    STATUS = [
        ("draft","Draft"),
        ("submitted","Submitted"),
        ("verified","Verified"),
        ("approved","Approved"),
        ("paid","Paid"),
        ("closed","Closed"),
        ("rejected","Rejected"),
    ]
    reference = models.CharField(max_length=60, unique=True)
    member = models.ForeignKey(PensionMember, on_delete=models.PROTECT, related_name="retirement_cases")
    separation = models.ForeignKey("hrmis.Separation", on_delete=models.SET_NULL, null=True, blank=True, related_name="retirement_cases")
    retirement_date = models.DateField()
    years_of_service = models.DecimalField(max_digits=6, decimal_places=2)
    final_pensionable_salary = models.DecimalField(max_digits=18, decimal_places=2)
    annual_pension = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    monthly_pension = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    gratuity_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    lump_sum_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="retirement_cases_prepared")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="retirement_cases_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.years_of_service < 0:
            raise ValidationError("Years of service cannot be negative.")

class GratuityCase(models.Model):
    """GratuityCase."""
    STATUS = [("draft","Draft"),("submitted","Submitted"),("approved","Approved"),("paid","Paid"),("rejected","Rejected")]
    reference = models.CharField(max_length=60, unique=True)
    employee = models.ForeignKey("payroll.Employee", on_delete=models.PROTECT, related_name="gratuity_cases")
    separation = models.ForeignKey("hrmis.Separation", on_delete=models.SET_NULL, null=True, blank=True, related_name="gratuity_cases")
    service_years = models.DecimalField(max_digits=6, decimal_places=2)
    qualifying_salary = models.DecimalField(max_digits=18, decimal_places=2)
    gratuity_rate = models.DecimalField(max_digits=8, decimal_places=4, default=0)
    amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gratuity_cases_prepared")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="gratuity_cases_approved")

class SurvivorBenefit(models.Model):
    """SurvivorBenefit."""
    STATUS = [("draft","Draft"),("approved","Approved"),("active","Active"),("closed","Closed")]
    reference = models.CharField(max_length=60, unique=True)
    member = models.ForeignKey(PensionMember, on_delete=models.PROTECT, related_name="survivor_benefits")
    beneficiary_name = models.CharField(max_length=200)
    relationship = models.CharField(max_length=80)
    date_of_birth = models.DateField(null=True, blank=True)
    percentage_share = models.DecimalField(max_digits=5, decimal_places=2)
    monthly_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)

    def clean(self):
        """clean."""
        if self.percentage_share <= 0 or self.percentage_share > 100:
            raise ValidationError("Percentage share must be between 0 and 100.")

class PensionPayrollRun(models.Model):
    """PensionPayrollRun."""
    STATUS = [("draft","Draft"),("calculated","Calculated"),("approved","Approved"),("paid","Paid")]
    reference = models.CharField(max_length=60, unique=True)
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    period = models.ForeignKey("ledger.AccountingPeriod", on_delete=models.PROTECT)
    gross_pension = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    net_pension = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="pension_payrolls_prepared")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="pension_payrolls_approved")
    created_at = models.DateTimeField(auto_now_add=True)

class PensionPayrollEntry(models.Model):
    """PensionPayrollEntry."""
    payroll_run = models.ForeignKey(PensionPayrollRun, on_delete=models.CASCADE, related_name="entries")
    member = models.ForeignKey(PensionMember, on_delete=models.PROTECT, related_name="pension_payroll_entries")
    gross_amount = models.DecimalField(max_digits=18, decimal_places=2)
    deduction_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=18, decimal_places=2)
    bank_account_number = models.CharField(max_length=100, blank=True)

class PensionDeduction(models.Model):
    """PensionDeduction."""
    TYPES = [("tax","Tax"),("loan","Loan"),("insurance","Insurance"),("court","Court Order"),("other","Other")]
    member = models.ForeignKey(PensionMember, on_delete=models.CASCADE, related_name="pension_deductions")
    deduction_type = models.CharField(max_length=20, choices=TYPES)
    description = models.CharField(max_length=180)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    active = models.BooleanField(default=True)

class PensionPaymentBatch(models.Model):
    """PensionPaymentBatch."""
    STATUS = [("draft","Draft"),("approved","Approved"),("sent","Sent to Treasury"),("paid","Paid")]
    reference = models.CharField(max_length=60, unique=True)
    payroll_run = models.OneToOneField(PensionPayrollRun, on_delete=models.PROTECT, related_name="payment_batch")
    bank_account = models.ForeignKey("treasury.GovernmentBankAccount", on_delete=models.PROTECT, related_name="pension_payment_batches")
    total_amount = models.DecimalField(max_digits=24, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="pension_batches_created")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="pension_batches_approved")
    created_at = models.DateTimeField(auto_now_add=True)
