"""Module: models.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class Risk(models.Model):
    """Risk."""
    LEVELS = [
        ("low","Low"),
        ("medium","Medium"),
        ("high","High"),
        ("critical","Critical"),
    ]
    STATUS = [
        ("open","Open"),
        ("mitigating","Mitigating"),
        ("accepted","Accepted"),
        ("closed","Closed"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="risks")
    category = models.CharField(max_length=100)
    title = models.CharField(max_length=220)
    description = models.TextField()
    likelihood = models.PositiveSmallIntegerField(default=1)
    impact = models.PositiveSmallIntegerField(default=1)
    inherent_level = models.CharField(max_length=20, choices=LEVELS, default="medium")
    residual_level = models.CharField(max_length=20, choices=LEVELS, default="medium")
    owner_name = models.CharField(max_length=180, blank=True)
    mitigation = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="open")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="risks_created")
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def score(self):
        """score."""
        return self.likelihood * self.impact

    def clean(self):
        """clean."""
        if not 1 <= self.likelihood <= 5 or not 1 <= self.impact <= 5:
            raise ValidationError("Likelihood and impact must each be between 1 and 5.")

    def __str__(self):
        """str."""
        return f"{self.reference} - {self.title}"

class AuditPlan(models.Model):
    """AuditPlan."""
    STATUS = [("draft","Draft"),("approved","Approved"),("active","Active"),("completed","Completed")]
    reference = models.CharField(max_length=50, unique=True)
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    title = models.CharField(max_length=200)
    scope = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="audit_plans_prepared")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="audit_plans_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """str."""
        return self.reference

class AuditEngagement(models.Model):
    """AuditEngagement."""
    STATUS = [
        ("planned","Planned"),
        ("fieldwork","Fieldwork"),
        ("reporting","Reporting"),
        ("completed","Completed"),
        ("cancelled","Cancelled"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    plan = models.ForeignKey(AuditPlan, on_delete=models.PROTECT, related_name="engagements")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="audit_engagements")
    title = models.CharField(max_length=220)
    audit_type = models.CharField(max_length=30, choices=[
        ("financial","Financial"),
        ("compliance","Compliance"),
        ("operational","Operational"),
        ("it","IT"),
        ("procurement","Procurement"),
        ("payroll","Payroll"),
        ("revenue","Revenue"),
        ("special","Special"),
    ], default="financial")
    start_date = models.DateField()
    end_date = models.DateField()
    lead_auditor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="audit_engagements_led")
    objectives = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default="planned")

    def clean(self):
        """clean."""
        if self.end_date < self.start_date:
            raise ValidationError("Audit engagement end date cannot be before start date.")

    def __str__(self):
        """str."""
        return self.reference

class AuditFinding(models.Model):
    """AuditFinding."""
    RATINGS = [
        ("low","Low"),
        ("medium","Medium"),
        ("high","High"),
        ("critical","Critical"),
    ]
    STATUS = [
        ("open","Open"),
        ("management_response","Management Response"),
        ("action_in_progress","Action In Progress"),
        ("resolved","Resolved"),
        ("closed","Closed"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    engagement = models.ForeignKey(AuditEngagement, on_delete=models.PROTECT, related_name="findings")
    title = models.CharField(max_length=220)
    condition = models.TextField()
    criteria = models.TextField(blank=True)
    cause = models.TextField(blank=True)
    effect = models.TextField(blank=True)
    recommendation = models.TextField()
    risk_rating = models.CharField(max_length=20, choices=RATINGS, default="medium")
    management_response = models.TextField(blank=True)
    responsible_officer = models.CharField(max_length=180, blank=True)
    target_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=30, choices=STATUS, default="open")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="audit_findings_created")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """str."""
        return self.reference

class CorrectiveAction(models.Model):
    """CorrectiveAction."""
    STATUS = [
        ("not_started","Not Started"),
        ("in_progress","In Progress"),
        ("completed","Completed"),
        ("overdue","Overdue"),
        ("verified","Verified"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    finding = models.ForeignKey(AuditFinding, on_delete=models.CASCADE, related_name="corrective_actions")
    action = models.TextField()
    owner_name = models.CharField(max_length=180)
    due_date = models.DateField()
    completion_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="not_started")
    evidence = models.TextField(blank=True)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="corrective_actions_verified")

class AnomalyRule(models.Model):
    """AnomalyRule."""
    RULE_TYPES = [
        ("duplicate_supplier_invoice","Duplicate Supplier Invoice"),
        ("duplicate_bank_account","Duplicate Payroll Bank Account"),
        ("large_payment","Large Payment"),
        ("split_purchase","Potential Split Purchase"),
        ("over_budget_attempt","Over Budget Attempt"),
        ("repeated_failed_controls","Repeated Failed Controls"),
        ("overdue_advance","Overdue Advance"),
        ("manual_journal","Manual Journal Review"),
    ]
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=180)
    rule_type = models.CharField(max_length=50, choices=RULE_TYPES)
    threshold_amount = models.DecimalField(max_digits=22, decimal_places=2, null=True, blank=True)
    enabled = models.BooleanField(default=True)
    description = models.TextField(blank=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class AnomalyAlert(models.Model):
    """AnomalyAlert."""
    STATUS = [("open","Open"),("investigating","Investigating"),("dismissed","Dismissed"),("confirmed","Confirmed"),("resolved","Resolved")]
    SEVERITY = [("low","Low"),("medium","Medium"),("high","High"),("critical","Critical")]
    reference = models.CharField(max_length=50, unique=True)
    rule = models.ForeignKey(AnomalyRule, on_delete=models.PROTECT, related_name="alerts")
    module = models.CharField(max_length=50)
    transaction_reference = models.CharField(max_length=100, blank=True)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.SET_NULL, null=True, blank=True, related_name="anomaly_alerts")
    amount = models.DecimalField(max_digits=22, decimal_places=2, null=True, blank=True)
    severity = models.CharField(max_length=20, choices=SEVERITY, default="medium")
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default="open")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="anomaly_alerts_assigned")
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        """str."""
        return self.reference
