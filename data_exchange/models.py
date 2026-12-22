"""Module: models.
"""
from django.conf import settings
from django.db import models

class DataExchangeJob(models.Model):
    """DataExchangeJob."""
    DIRECTIONS = [("import","Import"),("export","Export"),("template","Template Download")]
    STATUS = [("started","Started"),("completed","Completed"),("completed_errors","Completed with Errors"),("failed","Failed")]

    reference = models.CharField(max_length=60, unique=True)
    dataset = models.CharField(max_length=80)
    direction = models.CharField(max_length=20, choices=DIRECTIONS)
    original_filename = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=30, choices=STATUS, default="started")
    total_rows = models.PositiveIntegerField(default=0)
    successful_rows = models.PositiveIntegerField(default=0)
    failed_rows = models.PositiveIntegerField(default=0)
    error_report = models.TextField(blank=True)
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="data_exchange_jobs")
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Meta."""
        ordering = ["-created_at"]

    def __str__(self):
        """str."""
        return self.reference
