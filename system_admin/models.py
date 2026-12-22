"""Module: models.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class SystemSetting(models.Model):
    """SystemSetting."""
    DATA_TYPES = [
        ("string","String"),
        ("integer","Integer"),
        ("decimal","Decimal"),
        ("boolean","Boolean"),
        ("json","JSON"),
    ]
    key = models.CharField(max_length=120, unique=True)
    value = models.TextField(blank=True)
    data_type = models.CharField(max_length=20, choices=DATA_TYPES, default="string")
    description = models.CharField(max_length=250, blank=True)
    sensitive = models.BooleanField(default=False)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        """str."""
        return self.key

class RoleProfile(models.Model):
    """RoleProfile."""
    code = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    django_group = models.OneToOneField("auth.Group", on_delete=models.CASCADE, related_name="gifmis_role_profile")
    is_system_role = models.BooleanField(default=False)
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class ApprovalMatrix(models.Model):
    """ApprovalMatrix."""
    module = models.CharField(max_length=60)
    transaction_type = models.CharField(max_length=80)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.CASCADE, null=True, blank=True, related_name="approval_matrices")
    min_amount = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    max_amount = models.DecimalField(max_digits=22, decimal_places=2, null=True, blank=True)
    maker_role = models.ForeignKey(RoleProfile, on_delete=models.PROTECT, related_name="maker_matrices")
    checker_role = models.ForeignKey(RoleProfile, on_delete=models.PROTECT, related_name="checker_matrices")
    approver_role = models.ForeignKey(RoleProfile, on_delete=models.PROTECT, related_name="approver_matrices")
    requires_second_approver = models.BooleanField(default=False)
    active = models.BooleanField(default=True)

    class Meta:
        """Meta."""
        ordering = ["module","transaction_type","min_amount"]

    def clean(self):
        """clean."""
        if self.max_amount is not None and self.max_amount < self.min_amount:
            raise ValidationError("Maximum amount cannot be below minimum amount.")

class UserSecurityProfile(models.Model):
    """UserSecurityProfile."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="security_profile")
    mfa_required = models.BooleanField(default=False)
    mfa_enrolled = models.BooleanField(default=False)
    force_password_change = models.BooleanField(default=False)
    account_locked = models.BooleanField(default=False)
    failed_login_count = models.PositiveIntegerField(default=0)
    last_password_change = models.DateTimeField(null=True, blank=True)
    allowed_ip_ranges = models.TextField(blank=True, help_text="Comma-separated CIDR/IP entries.")
    session_timeout_minutes = models.PositiveIntegerField(default=30)
    updated_at = models.DateTimeField(auto_now=True)

class DocumentAttachment(models.Model):
    """DocumentAttachment."""
    module = models.CharField(max_length=60)
    transaction_reference = models.CharField(max_length=100)
    title = models.CharField(max_length=180)
    file = models.FileField(upload_to="attachments/%Y/%m/")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    checksum_sha256 = models.CharField(max_length=64, blank=True)
    confidential = models.BooleanField(default=False)

    class Meta:
        """Meta."""
        ordering = ["-uploaded_at"]

class Notification(models.Model):
    """Notification."""
    TYPES = [
        ("info","Information"),
        ("approval","Approval"),
        ("warning","Warning"),
        ("alert","Alert"),
        ("system","System"),
    ]
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="gifmis_notifications")
    notification_type = models.CharField(max_length=20, choices=TYPES, default="info")
    title = models.CharField(max_length=180)
    message = models.TextField()
    module = models.CharField(max_length=60, blank=True)
    transaction_reference = models.CharField(max_length=100, blank=True)
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Meta."""
        ordering = ["-created_at"]

class IntegrationEndpoint(models.Model):
    """IntegrationEndpoint."""
    AUTH_TYPES = [
        ("none","None"),
        ("api_key","API Key"),
        ("basic","Basic Authentication"),
        ("oauth2","OAuth2"),
        ("mutual_tls","Mutual TLS"),
    ]
    code = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=180)
    base_url = models.URLField()
    auth_type = models.CharField(max_length=20, choices=AUTH_TYPES, default="none")
    enabled = models.BooleanField(default=True)
    timeout_seconds = models.PositiveIntegerField(default=30)
    description = models.TextField(blank=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class IntegrationLog(models.Model):
    """IntegrationLog."""
    DIRECTIONS = [("inbound","Inbound"),("outbound","Outbound")]
    STATUS = [("success","Success"),("failed","Failed"),("pending","Pending")]
    endpoint = models.ForeignKey(IntegrationEndpoint, on_delete=models.SET_NULL, null=True, blank=True, related_name="logs")
    direction = models.CharField(max_length=20, choices=DIRECTIONS)
    operation = models.CharField(max_length=120)
    correlation_id = models.CharField(max_length=100, db_index=True)
    request_payload = models.JSONField(default=dict, blank=True)
    response_payload = models.JSONField(default=dict, blank=True)
    http_status = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="pending")
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        ordering = ["-created_at"]

class ApiClient(models.Model):
    """ApiClient."""
    name = models.CharField(max_length=180)
    client_id = models.CharField(max_length=100, unique=True)
    api_key_hash = models.CharField(max_length=128)
    active = models.BooleanField(default=True)
    allowed_scopes = models.TextField(blank=True, help_text="Comma-separated scopes.")
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        """str."""
        return self.name

class BackupRecord(models.Model):
    """BackupRecord."""
    STATUS = [("started","Started"),("completed","Completed"),("failed","Failed")]
    backup_type = models.CharField(max_length=30, choices=[
        ("database","Database"),
        ("media","Media"),
        ("full","Full"),
    ], default="database")
    file_path = models.CharField(max_length=300)
    checksum_sha256 = models.CharField(max_length=64, blank=True)
    size_bytes = models.BigIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="started")
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    initiated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    notes = models.TextField(blank=True)
