"""Module: models.
"""
from django.conf import settings
from django.db import models

class DocumentTemplate(models.Model):
    """DocumentTemplate."""
    TYPES = [
        ("purchase_order","Purchase Order"),
        ("payment_voucher","Payment Voucher"),
        ("revenue_receipt","Revenue Receipt"),
        ("commitment_certificate","Commitment Certificate"),
        ("payroll_summary","Payroll Summary"),
        ("asset_form","Asset Registration Form"),
        ("advance_form","Staff Advance Form"),
        ("project_summary","Project Summary"),
        ("debt_schedule","Debt Service Schedule"),
        ("audit_finding","Audit Finding"),
    ]
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=180)
    document_type = models.CharField(max_length=50, choices=TYPES)
    title = models.CharField(max_length=180)
    footer_text = models.CharField(max_length=250, blank=True)
    include_qr = models.BooleanField(default=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class GeneratedDocument(models.Model):
    """GeneratedDocument."""
    STATUS = [("generated","Generated"),("void","Void"),("superseded","Superseded")]
    reference = models.CharField(max_length=60, unique=True)
    template = models.ForeignKey(DocumentTemplate, on_delete=models.PROTECT, related_name="generated_documents")
    module = models.CharField(max_length=60)
    transaction_reference = models.CharField(max_length=100, db_index=True)
    document_type = models.CharField(max_length=50)
    title = models.CharField(max_length=200)
    verification_code = models.CharField(max_length=64, unique=True, db_index=True)
    file_path = models.CharField(max_length=300)
    checksum_sha256 = models.CharField(max_length=64)
    status = models.CharField(max_length=20, choices=STATUS, default="generated")
    generated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="official_documents_generated")
    generated_at = models.DateTimeField(auto_now_add=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        """Meta."""
        ordering = ["-generated_at"]

    def __str__(self):
        """str."""
        return self.reference

class VerificationEvent(models.Model):
    """VerificationEvent."""
    document = models.ForeignKey(GeneratedDocument, on_delete=models.CASCADE, related_name="verification_events")
    verified_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    result = models.CharField(max_length=20, choices=[("valid","Valid"),("invalid","Invalid")])

class DocumentVoidRecord(models.Model):
    """DocumentVoidRecord."""
    document = models.OneToOneField(GeneratedDocument, on_delete=models.CASCADE, related_name="void_record")
    reason = models.TextField()
    voided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    voided_at = models.DateTimeField(auto_now_add=True)
