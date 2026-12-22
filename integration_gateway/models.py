"""Module: models.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class ExternalSystem(models.Model):
    """ExternalSystem."""
    TYPES = [
        ("bank", "Bank / Central Bank"),
        ("tax", "Tax / Revenue System"),
        ("customs", "Customs"),
        ("hrmis", "HRMIS / Payroll"),
        ("procurement", "Procurement"),
        ("identity", "Identity Provider"),
        ("debt", "Debt Management"),
        ("project", "Project / Donor System"),
        ("statistics", "Statistics / Reporting"),
        ("other", "Other"),
    ]
    STATUS = [
        ("draft", "Draft"),
        ("active", "Active"),
        ("suspended", "Suspended"),
        ("retired", "Retired"),
    ]

    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=180)
    system_type = models.CharField(max_length=30, choices=TYPES)
    owner = models.CharField(max_length=180, blank=True)
    base_url = models.URLField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    supports_inbound = models.BooleanField(default=False)
    supports_outbound = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"


class IntegrationEndpoint(models.Model):
    """IntegrationEndpoint."""
    METHODS = [
        ("GET", "GET"), ("POST", "POST"), ("PUT", "PUT"),
        ("PATCH", "PATCH"), ("DELETE", "DELETE")
    ]
    AUTH = [
        ("none", "None"),
        ("api_key", "API Key"),
        ("oauth2", "OAuth 2.0"),
        ("mtls", "Mutual TLS"),
        ("hmac", "HMAC Signature"),
        ("oidc", "OpenID Connect"),
    ]

    system = models.ForeignKey(
        ExternalSystem, on_delete=models.PROTECT, related_name="endpoints"
    )
    code = models.CharField(max_length=80)
    name = models.CharField(max_length=180)
    path = models.CharField(max_length=300)
    method = models.CharField(max_length=10, choices=METHODS, default="POST")
    auth_method = models.CharField(max_length=20, choices=AUTH, default="api_key")
    timeout_seconds = models.PositiveIntegerField(default=30)
    max_retries = models.PositiveSmallIntegerField(default=3)
    active = models.BooleanField(default=True)
    allow_financial_posting = models.BooleanField(
        default=False,
        help_text="External systems must not directly post to the GL unless explicitly approved."
    )
    requires_approval = models.BooleanField(default=True)
    request_schema = models.JSONField(default=dict, blank=True)
    response_schema = models.JSONField(default=dict, blank=True)

    class Meta:
        """Meta."""
        unique_together = ("system", "code")

    def __str__(self):
        """str."""
        return f"{self.system.code}:{self.code}"


class IntegrationCredentialReference(models.Model):
    """
    Stores a reference to a secret held in an external secret manager.
    Actual secrets must not be stored in plaintext in GIFMIS.
    """
    endpoint = models.OneToOneField(
        IntegrationEndpoint, on_delete=models.CASCADE, related_name="credential_reference"
    )
    secret_reference = models.CharField(max_length=300)
    certificate_reference = models.CharField(max_length=300, blank=True)
    key_identifier = models.CharField(max_length=120, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    rotated_at = models.DateTimeField(null=True, blank=True)
    active = models.BooleanField(default=True)


class IntegrationMessage(models.Model):
    """IntegrationMessage."""
    DIRECTIONS = [("inbound", "Inbound"), ("outbound", "Outbound")]
    STATUS = [
        ("received", "Received"),
        ("queued", "Queued"),
        ("processing", "Processing"),
        ("succeeded", "Succeeded"),
        ("failed", "Failed"),
        ("dead_letter", "Dead Letter"),
        ("rejected", "Rejected"),
    ]

    reference = models.CharField(max_length=80, unique=True)
    endpoint = models.ForeignKey(
        IntegrationEndpoint, on_delete=models.PROTECT, related_name="messages"
    )
    direction = models.CharField(max_length=10, choices=DIRECTIONS)
    organization = models.ForeignKey(
        "organizations.OrganizationUnit",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="integration_messages",
    )
    correlation_id = models.CharField(max_length=100, blank=True, db_index=True)
    idempotency_key = models.CharField(max_length=150, blank=True, db_index=True)
    transaction_reference = models.CharField(max_length=120, blank=True, db_index=True)
    request_payload = models.JSONField(default=dict, blank=True)
    response_payload = models.JSONField(default=dict, blank=True)
    http_status = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="queued")
    attempts = models.PositiveSmallIntegerField(default=0)
    error_message = models.TextField(blank=True)
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Meta."""
        ordering = ["-received_at"]

    def clean(self):
        """clean."""
        if self.idempotency_key:
            qs = IntegrationMessage.objects.exclude(pk=self.pk).filter(
                endpoint=self.endpoint,
                direction=self.direction,
                idempotency_key=self.idempotency_key,
                status__in=["received", "queued", "processing", "succeeded"],
            )
            if qs.exists():
                raise ValidationError("Duplicate idempotency key for this endpoint.")


class IntegrationEvent(models.Model):
    """IntegrationEvent."""
    EVENT_TYPES = [
        ("request", "Request"),
        ("response", "Response"),
        ("retry", "Retry"),
        ("validation", "Validation"),
        ("security", "Security"),
        ("mapping", "Mapping"),
        ("error", "Error"),
    ]

    message = models.ForeignKey(
        IntegrationMessage, on_delete=models.CASCADE, related_name="events"
    )
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES)
    description = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class IntegrationMapping(models.Model):
    """IntegrationMapping."""
    TYPES = [
        ("organization", "Organization / BE"),
        ("account", "Chart of Accounts"),
        ("fund", "Fund"),
        ("programme", "Programme"),
        ("project", "Project"),
        ("economic", "Economic Classification"),
        ("funding_source", "Funding Source"),
        ("location", "Location"),
        ("cost_centre", "Cost Centre"),
        ("counterparty", "Counterparty"),
        ("supplier", "Supplier"),
        ("employee", "Employee"),
        ("other", "Other"),
    ]

    system = models.ForeignKey(
        ExternalSystem, on_delete=models.PROTECT, related_name="mappings"
    )
    mapping_type = models.CharField(max_length=30, choices=TYPES)
    external_code = models.CharField(max_length=120)
    gifmis_code = models.CharField(max_length=120)
    description = models.CharField(max_length=250, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        """Meta."""
        unique_together = ("system", "mapping_type", "external_code")


class WebhookSecurityProfile(models.Model):
    """WebhookSecurityProfile."""
    endpoint = models.OneToOneField(
        IntegrationEndpoint, on_delete=models.CASCADE, related_name="webhook_security"
    )
    require_https = models.BooleanField(default=True)
    require_hmac = models.BooleanField(default=True)
    allowed_ip_ranges = models.JSONField(default=list, blank=True)
    max_clock_skew_seconds = models.PositiveIntegerField(default=300)
    replay_protection = models.BooleanField(default=True)
    active = models.BooleanField(default=True)


class DeadLetterMessage(models.Model):
    """DeadLetterMessage."""
    message = models.OneToOneField(
        IntegrationMessage, on_delete=models.PROTECT, related_name="dead_letter_record"
    )
    reason = models.TextField()
    moved_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, related_name="integration_dead_letters_reviewed"
    )
    resolution = models.TextField(blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
