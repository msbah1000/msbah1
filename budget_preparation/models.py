"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class BudgetCycle(models.Model):
    """BudgetCycle."""
    STATUS = [
        ("draft","Draft"),
        ("call_issued","Budget Call Issued"),
        ("submissions","Submissions Open"),
        ("negotiation","Negotiation"),
        ("cabinet","Cabinet Review"),
        ("parliament","Parliament"),
        ("appropriated","Appropriated"),
        ("closed","Closed"),
    ]
    fiscal_year = models.OneToOneField("ledger.FiscalYear", on_delete=models.PROTECT, related_name="budget_cycle")
    title = models.CharField(max_length=180)
    mtef_years = models.PositiveIntegerField(default=3)
    submission_deadline = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="budget_cycles_created")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """str."""
        return f"{self.fiscal_year} - {self.title}"

class BudgetCallCircular(models.Model):
    """BudgetCallCircular."""
    reference = models.CharField(max_length=50, unique=True)
    cycle = models.ForeignKey(BudgetCycle, on_delete=models.CASCADE, related_name="call_circulars")
    issue_date = models.DateField()
    subject = models.CharField(max_length=220)
    policy_priorities = models.TextField()
    submission_guidance = models.TextField()
    wage_guidance = models.TextField(blank=True)
    development_budget_guidance = models.TextField(blank=True)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    issued_at = models.DateTimeField(auto_now_add=True)

class MTEFCeiling(models.Model):
    """MTEFCeiling."""
    cycle = models.ForeignKey(BudgetCycle, on_delete=models.CASCADE, related_name="ceilings")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="mtef_ceilings")
    year_number = models.PositiveIntegerField(default=1)
    recurrent_ceiling = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    development_ceiling = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    wage_ceiling = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    total_ceiling = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    notes = models.TextField(blank=True)

    class Meta:
        """Meta."""
        unique_together = ("cycle","organization","year_number")

    def clean(self):
        """clean."""
        expected = self.recurrent_ceiling + self.development_ceiling
        if self.total_ceiling != expected:
            raise ValidationError("Total ceiling must equal recurrent plus development ceiling.")

class BudgetSubmission(models.Model):
    """BudgetSubmission."""
    STATUS = [
        ("draft","Draft"),
        ("submitted","Submitted"),
        ("returned","Returned"),
        ("reviewed","Reviewed"),
        ("negotiated","Negotiated"),
        ("recommended","Recommended"),
        ("approved","Approved"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    cycle = models.ForeignKey(BudgetCycle, on_delete=models.PROTECT, related_name="submissions")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="budget_preparation_submissions")
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="budget_submissions_made")
    recurrent_request = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    development_request = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    wage_request = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    total_request = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    justification = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    submitted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def ceiling(self):
        """ceiling."""
        c = self.cycle.ceilings.filter(organization=self.organization, year_number=1).first()
        return c.total_ceiling if c else Decimal("0.00")

    @property
    def variance_to_ceiling(self):
        """variance to ceiling."""
        return self.total_request - self.ceiling

    def clean(self):
        """clean."""
        if self.total_request != self.recurrent_request + self.development_request:
            raise ValidationError("Total request must equal recurrent plus development request.")

class BudgetSubmissionLine(models.Model):
    """BudgetSubmissionLine."""
    submission = models.ForeignKey(BudgetSubmission, on_delete=models.CASCADE, related_name="lines")
    programme = models.ForeignKey("budget.Programme", on_delete=models.PROTECT)
    account = models.ForeignKey("coa.Account", on_delete=models.PROTECT)
    economic_classification = models.CharField(max_length=100, blank=True)
    activity = models.CharField(max_length=220, blank=True)
    recurrent_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    development_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    year2_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    year3_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    justification = models.TextField(blank=True)

    @property
    def year1_amount(self):
        """year1 amount."""
        return self.recurrent_amount + self.development_amount

class BudgetNegotiation(models.Model):
    """BudgetNegotiation."""
    reference = models.CharField(max_length=50, unique=True)
    submission = models.ForeignKey(BudgetSubmission, on_delete=models.PROTECT, related_name="negotiations")
    meeting_date = models.DateField()
    requested_amount = models.DecimalField(max_digits=22, decimal_places=2)
    recommended_amount = models.DecimalField(max_digits=22, decimal_places=2)
    recurrent_recommended = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    development_recommended = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    chaired_by = models.CharField(max_length=180, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.recommended_amount != self.recurrent_recommended + self.development_recommended:
            raise ValidationError("Recommended total must equal recurrent plus development recommendation.")

class CabinetCeiling(models.Model):
    """CabinetCeiling."""
    cycle = models.ForeignKey(BudgetCycle, on_delete=models.CASCADE, related_name="cabinet_ceilings")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    recurrent_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    development_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    cabinet_date = models.DateField()
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    class Meta:
        """Meta."""
        unique_together = ("cycle","organization")

    def clean(self):
        """clean."""
        if self.total_amount != self.recurrent_amount + self.development_amount:
            raise ValidationError("Cabinet total must equal recurrent plus development amounts.")

class AppropriationAct(models.Model):
    """AppropriationAct."""
    STATUS = [("draft","Draft"),("tabled","Tabled"),("passed","Passed"),("assented","Assented")]
    reference = models.CharField(max_length=50, unique=True)
    cycle = models.OneToOneField(BudgetCycle, on_delete=models.PROTECT, related_name="appropriation_act")
    bill_number = models.CharField(max_length=100, blank=True)
    tabled_date = models.DateField(null=True, blank=True)
    passed_date = models.DateField(null=True, blank=True)
    assent_date = models.DateField(null=True, blank=True)
    total_appropriation = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

class AppropriationLine(models.Model):
    """AppropriationLine."""
    act = models.ForeignKey(AppropriationAct, on_delete=models.CASCADE, related_name="lines")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    programme = models.ForeignKey("budget.Programme", on_delete=models.PROTECT, null=True, blank=True)
    recurrent_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    development_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)

    def clean(self):
        """clean."""
        if self.total_amount != self.recurrent_amount + self.development_amount:
            raise ValidationError("Appropriation line total mismatch.")

class SupplementaryBudget(models.Model):
    """SupplementaryBudget."""
    STATUS = [("draft","Draft"),("submitted","Submitted"),("approved","Approved"),("rejected","Rejected")]
    reference = models.CharField(max_length=50, unique=True)
    cycle = models.ForeignKey(BudgetCycle, on_delete=models.PROTECT, related_name="supplementary_budgets")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    reason = models.TextField()
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="supplementary_budgets_requested")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="supplementary_budgets_approved")
    created_at = models.DateTimeField(auto_now_add=True)

class BudgetVirement(models.Model):
    """BudgetVirement."""
    STATUS = [("draft","Draft"),("submitted","Submitted"),("approved","Approved"),("rejected","Rejected")]
    reference = models.CharField(max_length=50, unique=True)
    cycle = models.ForeignKey(BudgetCycle, on_delete=models.PROTECT, related_name="virements")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT)
    from_budget_line = models.ForeignKey("budget.BudgetLine", on_delete=models.PROTECT, related_name="budget_preparation_virements_out")
    to_budget_line = models.ForeignKey("budget.BudgetLine", on_delete=models.PROTECT, related_name="budget_preparation_virements_in")
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="budget_preparation_virements_requested")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="budget_preparation_virements_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.amount <= 0:
            raise ValidationError("Virement amount must be greater than zero.")
        if self.from_budget_line_id == self.to_budget_line_id:
            raise ValidationError("Source and destination budget lines must differ.")

class ApprovedEstimateBook(models.Model):
    """ApprovedEstimateBook."""
    reference = models.CharField(max_length=50, unique=True)
    cycle = models.OneToOneField(BudgetCycle, on_delete=models.PROTECT, related_name="estimate_book")
    title = models.CharField(max_length=200)
    publication_date = models.DateField()
    total_recurrent = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    total_development = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    total_budget = models.DecimalField(max_digits=24, decimal_places=2, default=0)
    published_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
