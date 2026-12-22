"""Module: services.
"""
import uuid
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from audit.models import AuditLog
from core.sequences import next_reference
from .models import IntegrationMessage, IntegrationEvent, DeadLetterMessage


def create_inbound_message(
    *, endpoint, payload, organization=None, correlation_id="",
    idempotency_key="", transaction_reference=""
):
    """create inbound message."""
    if not endpoint.active or not endpoint.system.status == "active":
        raise ValidationError("Integration endpoint is not active.")

    msg = IntegrationMessage(
        reference=next_reference("API"),
        endpoint=endpoint,
        direction="inbound",
        organization=organization,
        correlation_id=correlation_id or str(uuid.uuid4()),
        idempotency_key=idempotency_key,
        transaction_reference=transaction_reference,
        request_payload=payload,
        status="received",
    )
    msg.full_clean()
    msg.save()
    IntegrationEvent.objects.create(
        message=msg, event_type="request",
        description="Inbound integration message accepted."
    )
    return msg


def queue_outbound_message(
    *, endpoint, payload, organization=None,
    correlation_id="", idempotency_key="", transaction_reference=""
):
    """queue outbound message."""
    if not endpoint.active or endpoint.system.status != "active":
        raise ValidationError("Integration endpoint is not active.")
    if not endpoint.system.supports_outbound:
        raise ValidationError("External system is not enabled for outbound messages.")

    msg = IntegrationMessage(
        reference=next_reference("API"),
        endpoint=endpoint,
        direction="outbound",
        organization=organization,
        correlation_id=correlation_id or str(uuid.uuid4()),
        idempotency_key=idempotency_key,
        transaction_reference=transaction_reference,
        request_payload=payload,
        status="queued",
    )
    msg.full_clean()
    msg.save()
    IntegrationEvent.objects.create(
        message=msg, event_type="request",
        description="Outbound integration message queued."
    )
    return msg


@transaction.atomic
def mark_succeeded(message, response_payload=None, http_status=200):
    """mark succeeded."""
    message.status = "succeeded"
    message.response_payload = response_payload or {}
    message.http_status = http_status
    message.processed_at = timezone.now()
    message.save(update_fields=[
        "status", "response_payload", "http_status", "processed_at"
    ])
    IntegrationEvent.objects.create(
        message=message, event_type="response",
        description=f"Integration message succeeded with HTTP {http_status}."
    )
    return message


@transaction.atomic
def mark_failed(message, error_message, http_status=None):
    """mark failed."""
    message.attempts += 1
    message.error_message = error_message
    message.http_status = http_status
    max_retries = message.endpoint.max_retries

    if message.attempts >= max_retries:
        message.status = "dead_letter"
        DeadLetterMessage.objects.get_or_create(
            message=message,
            defaults={"reason": error_message},
        )
    else:
        message.status = "failed"

    message.processed_at = timezone.now()
    message.save(update_fields=[
        "attempts", "error_message", "http_status", "status", "processed_at"
    ])
    IntegrationEvent.objects.create(
        message=message, event_type="error",
        description=error_message,
        metadata={"attempt": message.attempts, "max_retries": max_retries},
    )
    return message


def assert_financial_posting_allowed(endpoint):
    """assert financial posting allowed."""
    if not endpoint.allow_financial_posting:
        raise ValidationError(
            "This external endpoint is not permitted to initiate direct financial posting."
        )
    if endpoint.requires_approval:
        raise ValidationError(
            "Financial transaction requires GIFMIS workflow approval before posting."
        )
    return True


def audit_integration_action(user, message, description):
    """audit integration action."""
    AuditLog.objects.create(
        user=user,
        action="update",
        module="integration_gateway",
        record_reference=message.reference,
        description=description,
    )
