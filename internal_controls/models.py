"""Module: models.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class ControlRule(models.Model):
    """ControlRule."""
    SEVERITY = [
        ("info", "Information"),
        ("warning", "Warning"),
        ("exception", "Exception"),
        ("block", "Block"),
    ]
    RULE_TYPES = [
        ("sod", "Segregation of Duties"),
        ("duplicate", "Duplicate Detection"),
        ("budget", "Budget Control"),
        ("workflow", "Workflow Control"),
        ("security", "Security / Access"),
        ("reconciliation", "Reconciliation"),
        ("period", "Accounting Period"),
        ("master_data", "Master Data"),
        ("anomaly", "Anomaly / Fraud Indicator"),
        ("other", "Other"),
    ]

    code = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=200)
    rule_type = models.CharField(max_length=30, choices=RULE_TYPES)
    module = models.CharField(max_length=60, blank=True)
    transaction_type = models.CharField(max_length=80, blank=True)
    severity = models.CharField(max_length=20, choices=SEVERITY, default="warning")
    description = models.TextField(blank=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"


class SegregationOfDutiesRule(models.Model):
    """SegregationOfDutiesRule."""
    code = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=200)
    module = models.CharField(max_length=60)
    transaction_type = models.CharField(max_length=80)
    first_role = models.CharField(max_length=100)
    second_role = models.CharField(max_length=100)
    same_user_forbidden = models.BooleanField(default=True)
    active = models.BooleanField(default=True)
    message = models.CharField(max_length=300, blank=True)

    def __str__(self):
        """str."""
        return self.name


class ControlException(models.Model):
    """ControlException."""
    STATUS = [
        ("open", "Open"),
        ("investigating", "Investigating"),
        ("resolved", "Resolved"),
        ("waived", "Waived"),
        ("closed", "Closed"),
    ]

    reference = models.CharField(max_length=80, unique=True)
    rule = models.ForeignKey(
        ControlRule, on_delete=models.PROTECT,
        null=True, blank=True, related_name="exceptions"
    )
    organization = models.ForeignKey(
        "organizations.OrganizationUnit",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="internal_control_exceptions",
    )
    module = models.CharField(max_length=60)
    transaction_type = models.CharField(max_length=80, blank=True)
    transaction_reference = models.CharField(max_length=120, blank=True, db_index=True)
    severity = models.CharField(max_length=20, choices=ControlRule.SEVERITY, default="warning")
    title = models.CharField(max_length=250)
    description = models.TextField()
    detected_by = models.CharField(max_length=50, default="system")
    detected_at = models.DateTimeField(auto_now_add=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="internal_control_exceptions_assigned",
    )
    status = models.CharField(max_length=20, choices=STATUS, default="open")
    resolution = models.TextField(blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="internal_control_exceptions_resolved",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Meta."""
        ordering = ["-detected_at"]


class ComplianceRequirement(models.Model):
    """ComplianceRequirement."""
    STATUS = [("active","Active"),("retired","Retired")]

    code = models.CharField(max_length=60, unique=True)
    title = models.CharField(max_length=250)
    source = models.CharField(max_length=200, blank=True)
    description = models.TextField()
    owner_module = models.CharField(max_length=60, blank=True)
    evidence_required = models.TextField(blank=True)
    review_frequency_days = models.PositiveIntegerField(default=365)
    status = models.CharField(max_length=20, choices=STATUS, default="active")

    def __str__(self):
        """str."""
        return self.code


class ComplianceAssessment(models.Model):
    """ComplianceAssessment."""
    RESULT = [
        ("compliant","Compliant"),
        ("partial","Partially Compliant"),
        ("noncompliant","Non-Compliant"),
        ("not_applicable","Not Applicable"),
    ]

    requirement = models.ForeignKey(
        ComplianceRequirement, on_delete=models.PROTECT,
        related_name="internal_control_assessments"
    )
    organization = models.ForeignKey(
        "organizations.OrganizationUnit",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="internal_control_compliance_assessments"
    )
    assessment_date = models.DateField()
    result = models.CharField(max_length=30, choices=RESULT)
    observations = models.TextField(blank=True)
    assessed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="internal_control_compliance_assessments"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True,
        related_name="internal_control_compliance_assessments_approved"
    )
    next_review_date = models.DateField(null=True, blank=True)


class ControlEvidence(models.Model):
    """
    Evidence for a Phase 35 control exception or for an audit finding owned by
    the existing audit_compliance app. This avoids introducing a second audit
    case-management subsystem.
    """
    module = models.CharField(max_length=60)
    transaction_reference = models.CharField(max_length=120, blank=True)

    audit_finding = models.ForeignKey(
        "audit_compliance.AuditFinding",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="internal_control_evidence",
    )
    exception = models.ForeignKey(
        ControlException,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="evidence",
    )

    description = models.CharField(max_length=250)
    file = models.FileField(upload_to="internal_controls/evidence/")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="internal_control_evidence_uploaded",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if bool(self.audit_finding_id) == bool(self.exception_id):
            raise ValidationError(
                "Evidence must relate to either one audit finding or one control exception."
            )
