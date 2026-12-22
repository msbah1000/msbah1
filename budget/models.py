"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import Sum


class BudgetDocumentSequence(models.Model):
    """BudgetDocumentSequence."""
    DOC_TYPES = [
        ("SUB", "Budget Submission"),
        ("APP", "Appropriation"),
        ("VIR", "Virement"),
        ("SUP", "Supplementary Budget"),
        ("REL", "Budget Release"),
    ]
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    document_type = models.CharField(max_length=3, choices=DOC_TYPES)
    next_number = models.PositiveIntegerField(default=1)

    class Meta:
        """Meta."""
        unique_together = ("fiscal_year", "document_type")

    @classmethod
    def next_reference(cls, fiscal_year, document_type):
        """next reference."""
        with transaction.atomic():
            seq, _ = cls.objects.select_for_update().get_or_create(
                fiscal_year=fiscal_year,
                document_type=document_type,
                defaults={"next_number": 1},
            )
            number = seq.next_number
            seq.next_number += 1
            seq.save(update_fields=["next_number"])
        return f"{document_type}-{fiscal_year.name}-{number:06d}"


class Programme(models.Model):
    """Programme."""
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=200)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="programmes")
    parent = models.ForeignKey("self", on_delete=models.PROTECT, null=True, blank=True, related_name="children")
    active = models.BooleanField(default=True)

    class Meta:
        """Meta."""
        ordering = ["code"]

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"


class BudgetVersion(models.Model):
    """BudgetVersion."""
    VERSION_TYPES = [
        ("initial", "Initial Proposal"),
        ("revised", "Revised Proposal"),
        ("cabinet", "Cabinet Proposal"),
        ("legislative", "Legislative Proposal"),
        ("approved", "Approved Budget"),
        ("supplementary", "Supplementary Budget"),
    ]
    STATUS = [
        ("draft", "Draft"),
        ("open", "Open for Preparation"),
        ("submitted", "Submitted"),
        ("approved", "Approved"),
        ("locked", "Locked"),
    ]
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT, related_name="budget_versions")
    name = models.CharField(max_length=100)
    version_type = models.CharField(max_length=20, choices=VERSION_TYPES)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="budget_versions_created")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        unique_together = ("fiscal_year", "name")
        ordering = ["-fiscal_year__name", "id"]

    def __str__(self):
        """str."""
        return f"{self.fiscal_year} - {self.name}"


class BudgetCeiling(models.Model):
    """BudgetCeiling."""
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT, related_name="budget_ceilings")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="budget_ceilings")
    account = models.ForeignKey("coa.Account", on_delete=models.PROTECT, null=True, blank=True, related_name="budget_ceilings")
    programme = models.ForeignKey(Programme, on_delete=models.PROTECT, null=True, blank=True, related_name="ceilings")
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    remarks = models.TextField(blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        """Meta."""
        unique_together = ("fiscal_year", "organization", "account", "programme")

    def clean(self):
        """clean."""
        if self.amount < 0:
            raise ValidationError("Budget ceiling cannot be negative.")

    def __str__(self):
        """str."""
        return f"{self.fiscal_year} {self.organization} - {self.amount}"


class SubBudget(models.Model):
    """SubBudget - Level 2 of the budget hierarchy (Budget -> Sub Budget -> Sub Sub Budget Entity)."""
    version = models.ForeignKey(BudgetVersion, on_delete=models.CASCADE, related_name="sub_budgets")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="sub_budgets")
    programme = models.ForeignKey(Programme, on_delete=models.PROTECT, null=True, blank=True, related_name="sub_budgets")
    parent = models.ForeignKey("self", on_delete=models.PROTECT, null=True, blank=True, related_name="children")
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    allocated_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    active = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sub_budgets_created")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        unique_together = ("version", "code")
        ordering = ["version", "code"]

    def clean(self):
        """clean."""
        if self.parent_id and self.parent.version_id != self.version_id:
            raise ValidationError({"parent": "Parent sub-budget must belong to the same budget version."})
        if self.allocated_amount < 0:
            raise ValidationError({"allocated_amount": "Allocated amount cannot be negative."})

    @property
    def total_allocated(self):
        """Total allocated including child sub-budgets and entities."""
        from django.db.models import Sum
        child_sum = self.children.aggregate(v=Sum("allocated_amount"))["v"] or 0
        entity_sum = self.entities.aggregate(v=Sum("allocated_amount"))["v"] or 0
        return self.allocated_amount + child_sum + entity_sum

    def __str__(self):
        """str."""
        return f"{self.version} / {self.code} / {self.name}"


class SubSubBudgetEntity(models.Model):
    """SubSubBudgetEntity - Level 3 of the budget hierarchy (Budget -> Sub Budget -> Sub Sub Budget Entity)."""
    sub_budget = models.ForeignKey(SubBudget, on_delete=models.CASCADE, related_name="entities")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="sub_sub_budget_entities")
    account = models.ForeignKey("coa.Account", on_delete=models.PROTECT, related_name="sub_sub_budget_entities")
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    allocated_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    active = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sub_sub_budget_entities_created")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        unique_together = ("sub_budget", "code")
        ordering = ["sub_budget", "code"]

    def clean(self):
        """clean."""
        if self.organization_id != self.sub_budget.organization_id:
            raise ValidationError({"organization": "Entity organization must match its sub-budget organization."})
        if self.account.account_type not in ["expense", "asset"]:
            raise ValidationError({"account": "Sub-sub-budget entities must use an Expense or Asset account."})
        if self.allocated_amount < 0:
            raise ValidationError({"allocated_amount": "Allocated amount cannot be negative."})

    def __str__(self):
        """str."""
        return f"{self.sub_budget} / {self.code} / {self.name}"


class BudgetLine(models.Model):
    """BudgetLine."""
    version = models.ForeignKey(BudgetVersion, on_delete=models.CASCADE, related_name="lines")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="budget_lines")
    programme = models.ForeignKey(Programme, on_delete=models.PROTECT, null=True, blank=True, related_name="budget_lines")
    sub_budget = models.ForeignKey(SubBudget, on_delete=models.PROTECT, null=True, blank=True, related_name="budget_lines")
    sub_sub_budget_entity = models.ForeignKey(SubSubBudgetEntity, on_delete=models.PROTECT, null=True, blank=True, related_name="budget_lines")
    account = models.ForeignKey("coa.Account", on_delete=models.PROTECT, related_name="budget_lines")
    fund = models.ForeignKey("coa.AccountingDimension", on_delete=models.PROTECT, null=True, blank=True, related_name="budget_lines_as_fund", limit_choices_to={"dimension_type": "fund"})
    project = models.ForeignKey("coa.AccountingDimension", on_delete=models.PROTECT, null=True, blank=True, related_name="budget_lines_as_project", limit_choices_to={"dimension_type": "project"})
    funding_source = models.ForeignKey("coa.AccountingDimension", on_delete=models.PROTECT, null=True, blank=True, related_name="budget_lines_as_funding_source", limit_choices_to={"dimension_type": "funding_source"})
    function = models.ForeignKey("coa.AccountingDimension", on_delete=models.PROTECT, null=True, blank=True, related_name="budget_lines_as_function", limit_choices_to={"dimension_type": "function"})
    economic = models.ForeignKey("coa.AccountingDimension", on_delete=models.PROTECT, null=True, blank=True, related_name="budget_lines_as_economic", limit_choices_to={"dimension_type": "economic"})
    location = models.ForeignKey("coa.AccountingDimension", on_delete=models.PROTECT, null=True, blank=True, related_name="budget_lines_as_location", limit_choices_to={"dimension_type": "location"})
    cost_centre = models.ForeignKey("coa.AccountingDimension", on_delete=models.PROTECT, null=True, blank=True, related_name="budget_lines_as_cost_centre", limit_choices_to={"dimension_type": "cost_centre"})
    subprogramme = models.ForeignKey("coa.AccountingDimension", on_delete=models.PROTECT, null=True, blank=True, related_name="budget_lines_as_subprogramme", limit_choices_to={"dimension_type": "subprogramme"})
    loan_grant = models.ForeignKey("coa.AccountingDimension", on_delete=models.PROTECT, null=True, blank=True, related_name="budget_lines_as_loan_grant", limit_choices_to={"dimension_type": "counterparty"})
    description = models.CharField(max_length=250, blank=True)
    proposed_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    approved_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    supplementary_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    virement_in = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    virement_out = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    committed_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    actual_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)

    class Meta:
        """Meta."""
        ordering = ["organization__code", "account__code"]

    def clean(self):
        """clean."""
        for field in ["proposed_amount", "approved_amount", "supplementary_amount", "virement_in", "virement_out", "committed_amount", "actual_amount"]:
            if getattr(self, field) < 0:
                raise ValidationError({field: "Amount cannot be negative."})
        if self.account.account_type not in ["expense", "asset"]:
            raise ValidationError({"account": "Budget expenditure lines must use an Expense or Asset account."})
        if self.sub_sub_budget_entity_id and self.sub_sub_budget_entity.sub_budget_id != (self.sub_budget_id or self.sub_sub_budget_entity.sub_budget_id):
            raise ValidationError({"sub_sub_budget_entity": "Entity must belong to the selected sub-budget."})
        if self.sub_budget_id and self.sub_budget.version_id != self.version_id:
            raise ValidationError({"sub_budget": "Sub-budget must belong to the selected budget version."})
        if self.sub_sub_budget_entity_id and self.sub_sub_budget_entity.sub_budget.version_id != self.version_id:
            raise ValidationError({"sub_sub_budget_entity": "Sub-sub-budget entity must belong to the selected budget version."})
        if self.sub_sub_budget_entity_id and self.sub_sub_budget_entity.organization_id != self.organization_id:
            raise ValidationError({"organization": "Entity organization must match the budget line organization."})
        from coa.services import validate_coding_block
        validate_coding_block(
            account=self.account,
            organization=self.organization,
            module="budget",
            transaction_type="budget_line",
            fund=self.fund,
            programme=None,
            project=self.project,
            function=self.function,
            economic=self.economic,
            funding_source=self.funding_source,
            location=self.location,
            cost_centre=self.cost_centre,
            counterparty=None,
        )

    @property
    def revised_budget(self):
        """revised budget."""
        return self.approved_amount + self.supplementary_amount + self.virement_in - self.virement_out

    @property
    def available_budget(self):
        """available budget."""
        return self.revised_budget - self.committed_amount - self.actual_amount

    def __str__(self):
        """str."""
        return f"{self.version} / {self.organization.code} / {self.account.code}"


class BudgetSubmission(models.Model):
    """BudgetSubmission."""
    STATUS = [
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("under_review", "Under Review"),
        ("returned", "Returned for Revision"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]
    reference = models.CharField(max_length=50, unique=True, editable=False)
    version = models.ForeignKey(BudgetVersion, on_delete=models.PROTECT, related_name="submissions")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="budget_submissions")
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    justification = models.TextField(blank=True)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="budget_submissions")
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="budget_submissions_reviewed")
    review_comments = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        """save."""
        if not self.reference:
            self.reference = BudgetDocumentSequence.next_reference(self.version.fiscal_year, "SUB")
        super().save(*args, **kwargs)

    @property
    def total_proposed(self):
        """total proposed."""
        return self.version.lines.filter(organization=self.organization).aggregate(v=Sum("proposed_amount"))["v"] or Decimal("0.00")

    def __str__(self):
        """str."""
        return self.reference


class Appropriation(models.Model):
    """Appropriation."""
    STATUS = [("draft", "Draft"), ("approved", "Approved"), ("cancelled", "Cancelled")]
    reference = models.CharField(max_length=50, unique=True, editable=False)
    version = models.ForeignKey(BudgetVersion, on_delete=models.PROTECT, related_name="appropriations")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="appropriations")
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    appropriation_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="appropriations_created")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="appropriations_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        """save."""
        if not self.reference:
            self.reference = BudgetDocumentSequence.next_reference(self.version.fiscal_year, "APP")
        super().save(*args, **kwargs)

    def __str__(self):
        """str."""
        return self.reference


class BudgetRelease(models.Model):
    """BudgetRelease."""
    STATUS = [("draft", "Draft"), ("approved", "Approved"), ("released", "Released"), ("cancelled", "Cancelled")]
    reference = models.CharField(max_length=50, unique=True, editable=False)
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT, related_name="budget_releases")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="budget_releases")
    release_date = models.DateField()
    period_from = models.ForeignKey("ledger.AccountingPeriod", on_delete=models.PROTECT, related_name="releases_starting")
    period_to = models.ForeignKey("ledger.AccountingPeriod", on_delete=models.PROTECT, related_name="releases_ending")
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="budget_releases_created")

    def save(self, *args, **kwargs):
        """save."""
        if not self.reference:
            self.reference = BudgetDocumentSequence.next_reference(self.fiscal_year, "REL")
        super().save(*args, **kwargs)

    def clean(self):
        """clean."""
        if self.period_from.fiscal_year_id != self.fiscal_year_id or self.period_to.fiscal_year_id != self.fiscal_year_id:
            raise ValidationError("Release periods must belong to the selected fiscal year.")
        if self.period_from.period_no > self.period_to.period_no:
            raise ValidationError("Start period cannot be after end period.")

    def __str__(self):
        """str."""
        return self.reference


class VirementRequest(models.Model):
    """VirementRequest."""
    STATUS = [("draft", "Draft"), ("submitted", "Submitted"), ("approved", "Approved"), ("rejected", "Rejected")]
    reference = models.CharField(max_length=50, unique=True, editable=False)
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT, related_name="virements")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="virements")
    source_line = models.ForeignKey(BudgetLine, on_delete=models.PROTECT, related_name="virements_out")
    destination_line = models.ForeignKey(BudgetLine, on_delete=models.PROTECT, related_name="virements_in")
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="virements_requested")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="virements_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.source_line_id and self.destination_line_id and self.source_line_id == self.destination_line_id:
            raise ValidationError("Source and destination budget lines must be different.")
        if self.amount <= 0:
            raise ValidationError("Virement amount must be greater than zero.")
        if self.source_line_id and self.amount > self.source_line.available_budget:
            raise ValidationError("Virement exceeds the source line's available budget.")
        if self.source_line_id and self.source_line.version.fiscal_year_id != self.fiscal_year_id:
            raise ValidationError("Source line does not belong to this fiscal year.")
        if self.destination_line_id and self.destination_line.version.fiscal_year_id != self.fiscal_year_id:
            raise ValidationError("Destination line does not belong to this fiscal year.")

    def save(self, *args, **kwargs):
        """save."""
        if not self.reference:
            self.reference = BudgetDocumentSequence.next_reference(self.fiscal_year, "VIR")
        super().save(*args, **kwargs)

    def __str__(self):
        """str."""
        return self.reference


class SupplementaryBudget(models.Model):
    """SupplementaryBudget."""
    STATUS = [("draft", "Draft"), ("submitted", "Submitted"), ("approved", "Approved"), ("rejected", "Rejected")]
    reference = models.CharField(max_length=50, unique=True, editable=False)
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT, related_name="supplementary_budgets")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="supplementary_budgets")
    budget_line = models.ForeignKey(BudgetLine, on_delete=models.PROTECT, related_name="supplementary_requests")
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="supplementary_requested")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="supplementary_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.amount <= 0:
            raise ValidationError("Supplementary budget amount must be greater than zero.")
        if self.budget_line_id and self.budget_line.version.fiscal_year_id != self.fiscal_year_id:
            raise ValidationError("Budget line does not belong to this fiscal year.")

    def save(self, *args, **kwargs):
        """save."""
        if not self.reference:
            self.reference = BudgetDocumentSequence.next_reference(self.fiscal_year, "SUP")
        super().save(*args, **kwargs)

    def __str__(self):
        """str."""
        return self.reference

class WarrantRelease(models.Model):
    """WarrantRelease."""
    STATUS = [("draft", "Draft"), ("posted", "Posted"), ("cancelled", "Cancelled")]
    reference = models.CharField(max_length=80, unique=True)
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT, related_name="warrant_releases")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, null=True, blank=True, related_name="warrant_releases")
    budget_line = models.ForeignKey(BudgetLine, on_delete=models.PROTECT, null=True, blank=True, related_name="warrant_releases")
    month = models.CharField(max_length=20, blank=True)
    release_date = models.DateField(null=True, blank=True)
    amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    funds_available = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    release_balance = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="posted")
    source_system = models.CharField(max_length=30, default="cbms")
    source_id = models.CharField(max_length=60, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        ordering = ["-release_date", "-id"]

    def __str__(self):
        """str."""
        return self.reference


class BudgetActual(models.Model):
    """BudgetActual."""
    TX_TYPES = [("GEXP", "General Expenditure"), ("REVE", "Revenue"), ("ACCY", "Accumulated"), ("OTHER", "Other")]
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT, related_name="budget_actuals")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, null=True, blank=True, related_name="budget_actuals")
    budget_line = models.ForeignKey(BudgetLine, on_delete=models.PROTECT, null=True, blank=True, related_name="budget_actuals")
    account = models.ForeignKey("coa.Account", on_delete=models.PROTECT, null=True, blank=True, related_name="budget_actuals")
    period_month = models.PositiveSmallIntegerField(default=0)  # 0=annual/summary
    transaction_type = models.CharField(max_length=10, choices=TX_TYPES, default="GEXP")
    amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    source_system = models.CharField(max_length=30, default="cbms")
    source_ref = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        ordering = ["-fiscal_year_id", "period_month", "id"]

    def __str__(self):
        """str."""
        return f"{self.fiscal_year} {self.transaction_type} {self.amount}"
