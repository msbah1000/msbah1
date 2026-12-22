"""Module: models.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class PrivilegedAccessGrant(models.Model):
    """PrivilegedAccessGrant."""
    STATUS = [
        ("requested","Requested"),("approved","Approved"),("active","Active"),
        ("expired","Expired"),("revoked","Revoked"),("rejected","Rejected")
    ]
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="privileged_access_grants"
    )
    organization = models.ForeignKey(
        "organizations.OrganizationUnit", on_delete=models.PROTECT,
        null=True, blank=True, related_name="privileged_access_grants"
    )
    role_name = models.CharField(max_length=150)
    justification = models.TextField()
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS, default="requested")
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="privileged_access_requested"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, related_name="privileged_access_approved"
    )
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, related_name="privileged_access_revoked"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    def clean(self):
        """clean."""
        if self.valid_to <= self.valid_from:
            raise ValidationError("Privileged access expiry must be after its start time.")
        if self.approved_by_id and self.requested_by_id == self.approved_by_id:
            raise ValidationError("Privileged access requester cannot approve the same request.")


class AccessDelegation(models.Model):
    """AccessDelegation."""
    STATUS = [
        ("draft","Draft"),("approved","Approved"),("active","Active"),
        ("expired","Expired"),("revoked","Revoked")
    ]
    delegator = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="access_delegations_given"
    )
    delegate = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="access_delegations_received"
    )
    organization = models.ForeignKey(
        "organizations.OrganizationUnit", on_delete=models.PROTECT,
        related_name="access_delegations"
    )
    role_name = models.CharField(max_length=150)
    reason = models.TextField()
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, related_name="access_delegations_approved"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.delegator_id == self.delegate_id:
            raise ValidationError("A user cannot delegate a role to themselves.")
        if self.ends_at <= self.starts_at:
            raise ValidationError("Delegation end time must be after start time.")
        if self.delegate_id and self.organization_id:
            delegate_org = getattr(self.delegate, "organization_id", None)
            if delegate_org not in {None, self.organization_id}:
                raise ValidationError("Cross-BE delegation is not allowed by default.")


class AccessReviewCampaign(models.Model):
    """AccessReviewCampaign."""
    STATUS = [
        ("draft","Draft"),("open","Open"),("reviewing","Reviewing"),
        ("completed","Completed"),("cancelled","Cancelled")
    ]
    name = models.CharField(max_length=200)
    organization = models.ForeignKey(
        "organizations.OrganizationUnit", on_delete=models.PROTECT,
        null=True, blank=True, related_name="access_review_campaigns",
        help_text="Blank means Government-wide."
    )
    review_date = models.DateField()
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="access_reviews_created"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.due_date < self.review_date:
            raise ValidationError("Access review due date cannot be before review date.")


class AccessReviewItem(models.Model):
    """AccessReviewItem."""
    DECISION = [
        ("pending","Pending"),("retain","Retain"),("remove","Remove"),
        ("modify","Modify"),("suspend","Suspend")
    ]
    campaign = models.ForeignKey(
        AccessReviewCampaign, on_delete=models.CASCADE, related_name="items"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="access_review_items"
    )
    organization = models.ForeignKey(
        "organizations.OrganizationUnit", on_delete=models.PROTECT,
        null=True, blank=True, related_name="access_review_items"
    )
    current_roles = models.JSONField(default=list)
    current_groups = models.JSONField(default=list)
    privileged = models.BooleanField(default=False)
    decision = models.CharField(max_length=20, choices=DECISION, default="pending")
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, related_name="access_reviews_performed"
    )
    comments = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)


class LoginRiskEvent(models.Model):
    """LoginRiskEvent."""
    SEVERITY = [
        ("info","Information"),("warning","Warning"),
        ("high","High"),("critical","Critical")
    ]
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="login_risk_events"
    )
    username_attempted = models.CharField(max_length=150, blank=True)
    event_type = models.CharField(max_length=80)
    severity = models.CharField(max_length=20, choices=SEVERITY, default="warning")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    business_entity_code = models.CharField(max_length=2, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, related_name="login_risk_events_resolved"
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Meta."""
        ordering = ["-created_at"]


class AccessPolicy(models.Model):
    """AccessPolicy."""
    code = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    require_mfa = models.BooleanField(default=False)
    prohibit_shared_accounts = models.BooleanField(default=True)
    prohibit_cross_be_assignment = models.BooleanField(default=True)
    max_privileged_access_hours = models.PositiveIntegerField(default=8)
    inactivity_days_before_review = models.PositiveIntegerField(default=90)
    active = models.BooleanField(default=True)
