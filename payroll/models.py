"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class SalaryGrade(models.Model):
    """SalaryGrade."""
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=120)
    basic_salary = models.DecimalField(max_digits=18, decimal_places=2)
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class EstablishmentPost(models.Model):
    """EstablishmentPost."""
    STATUS = [("approved","Approved"),("frozen","Frozen"),("abolished","Abolished")]
    post_code = models.CharField(max_length=50, unique=True)
    title = models.CharField(max_length=180)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="establishment_posts")
    grade = models.ForeignKey(SalaryGrade, on_delete=models.PROTECT, related_name="posts")
    approved_positions = models.PositiveIntegerField(default=1)
    occupied_positions = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="approved")

    @property
    def vacant_positions(self):
        """vacant positions."""
        return max(self.approved_positions - self.occupied_positions, 0)

    def __str__(self):
        """str."""
        return f"{self.post_code} - {self.title}"

class Employee(models.Model):
    """Employee."""
    STATUS = [
        ("active","Active"),
        ("suspended","Suspended"),
        ("terminated","Terminated"),
        ("retired","Retired"),
        ("on_leave","On Leave"),
    ]
    employee_number = models.CharField(max_length=50, unique=True)
    national_id = models.CharField(max_length=100, unique=True)
    full_name = models.CharField(max_length=200)
    date_of_birth = models.DateField()
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="employees")
    post = models.ForeignKey(EstablishmentPost, on_delete=models.PROTECT, related_name="employees")
    grade = models.ForeignKey(SalaryGrade, on_delete=models.PROTECT, related_name="employees")
    appointment_date = models.DateField()
    bank_name = models.CharField(max_length=150)
    bank_account_name = models.CharField(max_length=150)
    bank_account_number = models.CharField(max_length=100)
    tax_id = models.CharField(max_length=80, blank=True)
    pension_number = models.CharField(max_length=80, blank=True)
    photo = models.ImageField(upload_to="employee_photos/", null=True, blank=True, help_text="Employee photograph")
    status = models.CharField(max_length=20, choices=STATUS, default="active")

    def clean(self):
        """clean."""
        if self.post_id and self.organization_id and self.post.organization_id != self.organization_id:
            raise ValidationError("Employee post does not belong to the selected organization.")
        if self.post_id and self.grade_id and self.post.grade_id != self.grade_id:
            raise ValidationError("Employee grade must match the approved establishment post grade.")
        if self.post_id and self.pk is None and self.post.vacant_positions <= 0:
            raise ValidationError("No approved vacant position is available for this post.")

    def __str__(self):
        """str."""
        return f"{self.employee_number} - {self.full_name}"

class AllowanceType(models.Model):
    """AllowanceType."""
    CALCULATION = [("fixed","Fixed Amount"),("percent_basic","Percentage of Basic Salary")]
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=150)
    calculation_method = models.CharField(max_length=20, choices=CALCULATION, default="fixed")
    default_value = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    taxable = models.BooleanField(default=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class DeductionType(models.Model):
    """DeductionType."""
    CALCULATION = [("fixed","Fixed Amount"),("percent_gross","Percentage of Gross"),("percent_basic","Percentage of Basic")]
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=150)
    calculation_method = models.CharField(max_length=20, choices=CALCULATION, default="fixed")
    default_value = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    statutory = models.BooleanField(default=False)
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class EmployeeAllowance(models.Model):
    """EmployeeAllowance."""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="allowances")
    allowance_type = models.ForeignKey(AllowanceType, on_delete=models.PROTECT)
    value = models.DecimalField(max_digits=18, decimal_places=2)
    active = models.BooleanField(default=True)

    class Meta:
        """Meta."""
        unique_together = ("employee","allowance_type")

class EmployeeDeduction(models.Model):
    """EmployeeDeduction."""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="deductions")
    deduction_type = models.ForeignKey(DeductionType, on_delete=models.PROTECT)
    value = models.DecimalField(max_digits=18, decimal_places=2)
    active = models.BooleanField(default=True)

    class Meta:
        """Meta."""
        unique_together = ("employee","deduction_type")

class PayrollRun(models.Model):
    """PayrollRun."""
    STATUS = [
        ("draft","Draft"),
        ("calculated","Calculated"),
        ("validated","Validated"),
        ("submitted","Submitted"),
        ("approved","Approved"),
        ("payment_ready","Payment Ready"),
        ("posted","Posted to Ledger"),
        ("paid","Paid"),
        ("cancelled","Cancelled"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    period = models.ForeignKey("ledger.AccountingPeriod", on_delete=models.PROTECT)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, null=True, blank=True)
    description = models.CharField(max_length=200)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    gross_total = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    deduction_total = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    net_total = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payroll_runs_prepared")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="payroll_runs_approved")
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    posted_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        """str."""
        return self.reference

class PayrollEntry(models.Model):
    """PayrollEntry."""
    payroll_run = models.ForeignKey(PayrollRun, on_delete=models.CASCADE, related_name="entries")
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="payroll_entries")
    basic_salary = models.DecimalField(max_digits=18, decimal_places=2)
    allowances_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    gross_pay = models.DecimalField(max_digits=18, decimal_places=2)
    deductions_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    net_pay = models.DecimalField(max_digits=18, decimal_places=2)
    bank_account_number = models.CharField(max_length=100)
    validation_status = models.CharField(max_length=20, choices=[
        ("unchecked","Unchecked"),
        ("passed","Passed"),
        ("exception","Exception"),
    ], default="unchecked")
    validation_notes = models.TextField(blank=True)
    line_snapshot = models.JSONField(default=dict, blank=True)

    class Meta:
        """Meta."""
        unique_together = ("payroll_run","employee")

class PayrollValidationIssue(models.Model):
    """PayrollValidationIssue."""
    SEVERITY = [("warning","Warning"),("critical","Critical")]
    payroll_run = models.ForeignKey(PayrollRun, on_delete=models.CASCADE, related_name="validation_issues")
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True)
    issue_code = models.CharField(max_length=60)
    description = models.CharField(max_length=250)
    severity = models.CharField(max_length=20, choices=SEVERITY, default="warning")
    resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

class PayrollPaymentBatch(models.Model):
    """PayrollPaymentBatch."""
    STATUS = [("draft","Draft"),("generated","Generated"),("released","Released"),("completed","Completed")]
    reference = models.CharField(max_length=50, unique=True)
    payroll_run = models.OneToOneField(PayrollRun, on_delete=models.PROTECT, related_name="payment_batch")
    treasury_bank_account = models.ForeignKey("treasury.GovernmentBankAccount", on_delete=models.PROTECT, related_name="payroll_batches")
    total_amount = models.DecimalField(max_digits=20, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    generated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payroll_batches_generated")
    generated_at = models.DateTimeField(auto_now_add=True)
    bank_file_reference = models.CharField(max_length=100, blank=True)

    def __str__(self):
        """str."""
        return self.reference

class PayrollPaymentItem(models.Model):
    """PayrollPaymentItem."""
    batch = models.ForeignKey(PayrollPaymentBatch, on_delete=models.CASCADE, related_name="items")
    payroll_entry = models.OneToOneField(PayrollEntry, on_delete=models.PROTECT, related_name="payment_item")
    employee_name = models.CharField(max_length=200)
    bank_name = models.CharField(max_length=150)
    bank_account_number = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    payment_status = models.CharField(max_length=20, choices=[
        ("pending","Pending"),("paid","Paid"),("failed","Failed")
    ], default="pending")
    bank_reference = models.CharField(max_length=120, blank=True)
