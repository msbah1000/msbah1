"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class Donor(models.Model):
    """Donor."""
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=180)
    donor_type = models.CharField(max_length=30, choices=[
        ("bilateral","Bilateral"),
        ("multilateral","Multilateral"),
        ("ngo","NGO"),
        ("government","Government"),
        ("other","Other"),
    ], default="multilateral")
    contact_name = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class Project(models.Model):
    """Project."""
    STATUS = [
        ("planned","Planned"),
        ("active","Active"),
        ("suspended","Suspended"),
        ("completed","Completed"),
        ("closed","Closed"),
    ]
    project_code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=220)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="projects")
    programme = models.ForeignKey("budget.Programme", on_delete=models.SET_NULL, null=True, blank=True, related_name="projects")
    start_date = models.DateField()
    end_date = models.DateField()
    approved_budget = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    counterpart_funding = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="planned")
    project_manager = models.CharField(max_length=180, blank=True)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="projects_created")
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def donor_commitment_total(self):
        """donor commitment total."""
        return sum((x.committed_amount for x in self.funding_agreements.all()), Decimal("0.00"))

    @property
    def disbursed_total(self):
        """disbursed total."""
        return sum((x.amount for x in self.disbursements.all()), Decimal("0.00"))

    @property
    def expenditure_total(self):
        """expenditure total."""
        return sum((x.amount for x in self.expenditures.all()), Decimal("0.00"))

    @property
    def available_funds(self):
        """available funds."""
        return self.disbursed_total + self.counterpart_funding - self.expenditure_total

    def clean(self):
        """clean."""
        if self.end_date < self.start_date:
            raise ValidationError("Project end date cannot be before start date.")

    def __str__(self):
        """str."""
        return f"{self.project_code} - {self.name}"

class FundingAgreement(models.Model):
    """FundingAgreement."""
    STATUS = [("draft","Draft"),("active","Active"),("completed","Completed"),("cancelled","Cancelled")]
    reference = models.CharField(max_length=50, unique=True)
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="funding_agreements")
    donor = models.ForeignKey(Donor, on_delete=models.PROTECT, related_name="funding_agreements")
    agreement_number = models.CharField(max_length=100, blank=True)
    currency = models.CharField(max_length=10, default="GMD")
    committed_amount = models.DecimalField(max_digits=22, decimal_places=2)
    grant_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    loan_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    signing_date = models.DateField(null=True, blank=True)
    effective_date = models.DateField(null=True, blank=True)
    closing_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    terms = models.TextField(blank=True)

    def clean(self):
        """clean."""
        if self.grant_amount + self.loan_amount != self.committed_amount:
            raise ValidationError("Grant plus loan amount must equal committed amount.")

    def __str__(self):
        """str."""
        return self.reference

class ProjectDisbursement(models.Model):
    """ProjectDisbursement."""
    STATUS = [("expected","Expected"),("received","Received"),("reconciled","Reconciled")]
    reference = models.CharField(max_length=50, unique=True)
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="disbursements")
    funding_agreement = models.ForeignKey(FundingAgreement, on_delete=models.PROTECT, related_name="disbursements")
    bank_account = models.ForeignKey("treasury.GovernmentBankAccount", on_delete=models.PROTECT, related_name="project_disbursements")
    expected_date = models.DateField(null=True, blank=True)
    received_date = models.DateField(null=True, blank=True)
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    currency = models.CharField(max_length=10, default="GMD")
    external_reference = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="expected")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.amount <= 0:
            raise ValidationError("Disbursement amount must be greater than zero.")

class ProjectMilestone(models.Model):
    """ProjectMilestone."""
    STATUS = [("not_started","Not Started"),("in_progress","In Progress"),("completed","Completed"),("delayed","Delayed")]
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="milestones")
    title = models.CharField(max_length=220)
    target_date = models.DateField()
    completion_date = models.DateField(null=True, blank=True)
    weight_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    physical_progress_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="not_started")
    remarks = models.TextField(blank=True)

    def clean(self):
        """clean."""
        if self.weight_percent < 0 or self.weight_percent > 100:
            raise ValidationError("Milestone weight must be between 0 and 100.")
        if self.physical_progress_percent < 0 or self.physical_progress_percent > 100:
            raise ValidationError("Physical progress must be between 0 and 100.")

class ProjectExpenditure(models.Model):
    """ProjectExpenditure."""
    reference = models.CharField(max_length=50, unique=True)
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="expenditures")
    expenditure_date = models.DateField()
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    source_module = models.CharField(max_length=50, choices=[
        ("procurement","Procurement"),
        ("payables","Accounts Payable"),
        ("payroll","Payroll"),
        ("journal","General Ledger"),
        ("manual","Manual"),
    ], default="manual")
    source_reference = models.CharField(max_length=100, blank=True)
    funding_agreement = models.ForeignKey(FundingAgreement, on_delete=models.SET_NULL, null=True, blank=True, related_name="expenditures")
    budget_line = models.ForeignKey("budget.BudgetLine", on_delete=models.SET_NULL, null=True, blank=True, related_name="project_expenditures")
    description = models.CharField(max_length=250)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.amount <= 0:
            raise ValidationError("Expenditure amount must be greater than zero.")
        if self.project_id and self.amount > self.project.available_funds:
            raise ValidationError("Project expenditure exceeds currently available project funds.")

class ProjectProgressReport(models.Model):
    """ProjectProgressReport."""
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="progress_reports")
    report_date = models.DateField()
    financial_progress_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    physical_progress_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    issues = models.TextField(blank=True)
    next_actions = models.TextField(blank=True)
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        for value in (self.financial_progress_percent, self.physical_progress_percent):
            if value < 0 or value > 100:
                raise ValidationError("Progress values must be between 0 and 100.")
