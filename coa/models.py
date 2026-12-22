"""Module: models.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class ChartOfAccountsVersion(models.Model):
    """ChartOfAccountsVersion."""
    STATUS = [
        ("draft", "Draft"),
        ("approved", "Approved"),
        ("active", "Active"),
        ("retired", "Retired"),
    ]
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=180)
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    description = models.TextField(blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, related_name="coa_versions_approved"
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Meta."""
        ordering = ["-effective_from", "code"]

    def clean(self):
        """clean."""
        if self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError("Effective-to date cannot be before effective-from date.")

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"


class Account(models.Model):
    """Account."""
    TYPES = [
        ("asset", "Asset"),
        ("liability", "Liability"),
        ("equity", "Equity / Net Assets"),
        ("revenue", "Revenue"),
        ("expense", "Expense"),
    ]
    NORMAL_BALANCE = [("debit", "Debit"), ("credit", "Credit")]
    CASH_FLOW = [
        ("none", "Not Classified"),
        ("operating", "Operating"),
        ("investing", "Investing"),
        ("financing", "Financing"),
    ]

    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=200)
    account_type = models.CharField(max_length=20, choices=TYPES)
    parent = models.ForeignKey(
        "self", on_delete=models.PROTECT, null=True, blank=True, related_name="children"
    )
    posting_allowed = models.BooleanField(default=True)
    active = models.BooleanField(default=True)

    # Enterprise CoA metadata
    coa_version = models.ForeignKey(
        ChartOfAccountsVersion, on_delete=models.PROTECT,
        null=True, blank=True, related_name="accounts"
    )
    normal_balance = models.CharField(
        max_length=10, choices=NORMAL_BALANCE, default="debit"
    )
    level = models.PositiveSmallIntegerField(default=1)
    description = models.TextField(blank=True)

    # Fiscal/statutory reporting mappings
    gfs_code = models.CharField(
        max_length=30, blank=True,
        help_text="Government Finance Statistics classification/mapping code."
    )
    ipsas_mapping = models.CharField(
        max_length=80, blank=True,
        help_text="Financial-statement / IPSAS reporting mapping."
    )
    cash_flow_classification = models.CharField(
        max_length=20, choices=CASH_FLOW, default="none"
    )

    # Control-account and dimension rules
    is_control_account = models.BooleanField(default=False)
    allow_manual_posting = models.BooleanField(default=True)
    requires_fund = models.BooleanField(default=False)
    requires_programme = models.BooleanField(default=False)
    requires_project = models.BooleanField(default=False)
    requires_function = models.BooleanField(default=False)
    requires_economic = models.BooleanField(default=False)
    requires_funding_source = models.BooleanField(default=False)
    requires_location = models.BooleanField(default=False)
    requires_cost_centre = models.BooleanField(default=False)

    class Meta:
        """Meta."""
        ordering = ["code"]

    def clean(self):
        """clean."""
        expected = "debit" if self.account_type in {"asset", "expense"} else "credit"
        self.normal_balance = expected
        if self.is_control_account and self.allow_manual_posting:
            raise ValidationError(
                "Control accounts must not allow uncontrolled manual posting."
            )
        if self.parent_id and self.parent_id == self.pk:
            raise ValidationError("An account cannot be its own parent.")

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"


class AccountingDimension(models.Model):
    """AccountingDimension."""
    TYPES = [
        ("fund", "Fund"),
        ("programme", "Programme"),
        ("subprogramme", "Subprogramme"),
        ("project", "Project"),
        ("activity", "Activity"),
        ("function", "Function"),
        ("economic", "Economic Classification"),
        ("location", "Geographic Location"),
        ("funding_source", "Funding Source"),
        ("cost_centre", "Cost Centre"),
        ("counterparty", "Counterparty"),
    ]

    dimension_type = models.CharField(max_length=30, choices=TYPES)
    code = models.CharField(max_length=30)
    name = models.CharField(max_length=200)
    parent = models.ForeignKey(
        "self", on_delete=models.PROTECT, null=True, blank=True, related_name="children"
    )
    organization = models.ForeignKey(
        "organizations.OrganizationUnit", on_delete=models.PROTECT,
        null=True, blank=True, related_name="accounting_dimensions",
        help_text="Leave blank for Government-wide dimensions."
    )
    level = models.PositiveSmallIntegerField(default=1)
    description = models.TextField(blank=True)
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        """Meta."""
        unique_together = ("dimension_type", "code", "organization")
        ordering = ["dimension_type", "code"]

    def clean(self):
        """clean."""
        if self.valid_from and self.valid_to and self.valid_to < self.valid_from:
            raise ValidationError("Dimension valid-to date cannot be before valid-from.")
        if self.parent_id:
            if self.parent.dimension_type != self.dimension_type:
                raise ValidationError("Dimension parent must be of the same dimension type.")
            if self.organization_id and self.parent.organization_id not in {None, self.organization_id}:
                raise ValidationError("Dimension parent must be Government-wide or belong to the same MDA.")

    def __str__(self):
        """str."""
        scope = f"BE {self.organization.be_code} " if self.organization_id and self.organization.be_code else ""
        return f"{scope}{self.get_dimension_type_display()}: {self.code} - {self.name}"


class ClassificationCrosswalk(models.Model):
    """ClassificationCrosswalk."""
    TYPES = [
        ("gfs", "GFS"),
        ("ipsas", "IPSAS / Financial Statement"),
        ("cofog", "COFOG / Functional"),
        ("budget", "Budget Classification"),
        ("legacy", "Legacy Chart"),
        ("other", "Other"),
    ]
    mapping_type = models.CharField(max_length=20, choices=TYPES)
    source_code = models.CharField(max_length=60)
    source_name = models.CharField(max_length=200, blank=True)
    account = models.ForeignKey(
        Account, on_delete=models.PROTECT, null=True, blank=True, related_name="crosswalks"
    )
    dimension = models.ForeignKey(
        AccountingDimension, on_delete=models.PROTECT,
        null=True, blank=True, related_name="crosswalks"
    )
    target_code = models.CharField(max_length=60)
    target_name = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        """Meta."""
        unique_together = ("mapping_type", "source_code", "target_code")

    def clean(self):
        """clean."""
        if bool(self.account_id) == bool(self.dimension_id):
            raise ValidationError(
                "Crosswalk must reference either one account or one dimension, not both/neither."
            )


class CodingBlockTemplate(models.Model):
    """
    Defines which classifications are mandatory for a business process.
    """
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=180)
    module = models.CharField(max_length=60)
    transaction_type = models.CharField(max_length=80)
    require_fund = models.BooleanField(default=False)
    require_programme = models.BooleanField(default=False)
    require_project = models.BooleanField(default=False)
    require_function = models.BooleanField(default=False)
    require_economic = models.BooleanField(default=False)
    require_funding_source = models.BooleanField(default=False)
    require_location = models.BooleanField(default=False)
    require_cost_centre = models.BooleanField(default=False)
    require_counterparty = models.BooleanField(default=False)
    active = models.BooleanField(default=True)

    class Meta:
        """Meta."""
        unique_together = ("module", "transaction_type")


class CodingBlockValidationRule(models.Model):
    """
    Optional compatibility/exclusion rules between accounts and dimensions.
    """
    RULES = [
        ("require", "Require Dimension"),
        ("forbid", "Forbid Dimension"),
        ("allow_value", "Allow Specific Value"),
        ("forbid_value", "Forbid Specific Value"),
    ]
    template = models.ForeignKey(
        CodingBlockTemplate, on_delete=models.CASCADE, related_name="validation_rules"
    )
    account = models.ForeignKey(
        Account, on_delete=models.CASCADE, null=True, blank=True, related_name="coding_rules"
    )
    dimension_type = models.CharField(max_length=30, choices=AccountingDimension.TYPES)
    rule_type = models.CharField(max_length=20, choices=RULES)
    dimension_value = models.ForeignKey(
        AccountingDimension, on_delete=models.PROTECT,
        null=True, blank=True, related_name="coding_validation_rules"
    )
    message = models.CharField(max_length=250, blank=True)
    active = models.BooleanField(default=True)


class GovernmentCodingBlock(models.Model):
    """
    Reusable coding block for budgets, journals and sub-ledgers.
    This can be attached to future transactional models without changing
    every table whenever a new reporting dimension is introduced.
    """
    organization = models.ForeignKey(
        "organizations.OrganizationUnit", on_delete=models.PROTECT,
        related_name="government_coding_blocks"
    )
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="coding_blocks")
    fund = models.ForeignKey(
        AccountingDimension, on_delete=models.PROTECT,
        null=True, blank=True, related_name="coding_blocks_fund"
    )
    programme = models.ForeignKey(
        AccountingDimension, on_delete=models.PROTECT,
        null=True, blank=True, related_name="coding_blocks_programme"
    )
    project = models.ForeignKey(
        AccountingDimension, on_delete=models.PROTECT,
        null=True, blank=True, related_name="coding_blocks_project"
    )
    function = models.ForeignKey(
        AccountingDimension, on_delete=models.PROTECT,
        null=True, blank=True, related_name="coding_blocks_function"
    )
    economic = models.ForeignKey(
        AccountingDimension, on_delete=models.PROTECT,
        null=True, blank=True, related_name="coding_blocks_economic"
    )
    funding_source = models.ForeignKey(
        AccountingDimension, on_delete=models.PROTECT,
        null=True, blank=True, related_name="coding_blocks_funding_source"
    )
    location = models.ForeignKey(
        AccountingDimension, on_delete=models.PROTECT,
        null=True, blank=True, related_name="coding_blocks_location"
    )
    cost_centre = models.ForeignKey(
        AccountingDimension, on_delete=models.PROTECT,
        null=True, blank=True, related_name="coding_blocks_cost_centre"
    )
    counterparty = models.ForeignKey(
        AccountingDimension, on_delete=models.PROTECT,
        null=True, blank=True, related_name="coding_blocks_counterparty"
    )
    description = models.CharField(max_length=250, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        """Meta."""
        indexes = [
            models.Index(fields=["organization", "account"]),
        ]

    def clean(self):
        """clean."""
        expected_types = {
            "fund": self.fund,
            "programme": self.programme,
            "project": self.project,
            "function": self.function,
            "economic": self.economic,
            "funding_source": self.funding_source,
            "location": self.location,
            "cost_centre": self.cost_centre,
            "counterparty": self.counterparty,
        }
        for dtype, obj in expected_types.items():
            if obj and obj.dimension_type != dtype:
                raise ValidationError({dtype: f"Selected value must be a {dtype} dimension."})
            if obj and obj.organization_id not in {None, self.organization_id}:
                raise ValidationError({dtype: "Dimension belongs to another Business Entity."})

        required = {
            "fund": self.account.requires_fund,
            "programme": self.account.requires_programme,
            "project": self.account.requires_project,
            "function": self.account.requires_function,
            "economic": self.account.requires_economic,
            "funding_source": self.account.requires_funding_source,
            "location": self.account.requires_location,
            "cost_centre": self.account.requires_cost_centre,
        }
        for field, must_exist in required.items():
            if must_exist and not getattr(self, f"{field}_id"):
                raise ValidationError({field: f"{field.replace('_',' ').title()} is required for this account."})

    @property
    def code_string(self):
        """code string."""
        parts = [
            f"BE{self.organization.be_code or self.organization.code}",
            self.fund.code if self.fund_id else "-",
            self.programme.code if self.programme_id else "-",
            self.project.code if self.project_id else "-",
            self.function.code if self.function_id else "-",
            self.economic.code if self.economic_id else "-",
            self.funding_source.code if self.funding_source_id else "-",
            self.location.code if self.location_id else "-",
            self.cost_centre.code if self.cost_centre_id else "-",
            self.account.code,
        ]
        return ".".join(parts)

    def __str__(self):
        """str."""
        return self.code_string
