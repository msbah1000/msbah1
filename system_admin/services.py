"""Module: services.
"""
import hashlib, json, secrets
from pathlib import Path
from django.contrib.auth.models import Group, Permission
from django.utils import timezone
from .models import (
    DocumentAttachment, Notification, IntegrationLog, UserSecurityProfile,
    ApiClient, BackupRecord
)

def checksum_file(field_file):
    """checksum file."""
    h = hashlib.sha256()
    field_file.open("rb")
    try:
        for chunk in iter(lambda: field_file.read(1024 * 1024), b""):
            h.update(chunk)
    finally:
        field_file.close()
    return h.hexdigest()

def save_attachment(attachment):
    """save attachment."""
    attachment.save()
    attachment.checksum_sha256 = checksum_file(attachment.file)
    attachment.save(update_fields=["checksum_sha256"])
    return attachment

def notify(user, title, message, notification_type="info", module="", transaction_reference=""):
    """notify."""
    return Notification.objects.create(
        recipient=user,
        title=title,
        message=message,
        notification_type=notification_type,
        module=module,
        transaction_reference=transaction_reference,
    )

def log_integration(*, endpoint=None, direction, operation, correlation_id, request_payload=None,
                    response_payload=None, http_status=None, status="pending", error_message=""):
    """log integration."""
    return IntegrationLog.objects.create(
        endpoint=endpoint,
        direction=direction,
        operation=operation,
        correlation_id=correlation_id,
        request_payload=request_payload or {},
        response_payload=response_payload or {},
        http_status=http_status,
        status=status,
        error_message=error_message,
    )

def generate_api_key():
    """generate api key."""
    raw = secrets.token_urlsafe(32)
    digest = hashlib.sha256(raw.encode()).hexdigest()
    return raw, digest

def verify_api_key(raw_key, client):
    """verify api key."""
    digest = hashlib.sha256(raw_key.encode()).hexdigest()
    return secrets.compare_digest(digest, client.api_key_hash)

def mark_login_failure(user):
    """mark login failure."""
    profile, _ = UserSecurityProfile.objects.get_or_create(user=user)
    profile.failed_login_count += 1
    if profile.failed_login_count >= 5:
        profile.account_locked = True
    profile.save(update_fields=["failed_login_count","account_locked","updated_at"])
    return profile

def clear_login_failures(user):
    """clear login failures."""
    profile, _ = UserSecurityProfile.objects.get_or_create(user=user)
    if profile.failed_login_count or profile.account_locked:
        profile.failed_login_count = 0
        profile.account_locked = False
        profile.save(update_fields=["failed_login_count","account_locked","updated_at"])
    return profile
