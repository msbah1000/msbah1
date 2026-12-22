"""Module: services.
"""
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from audit.models import AuditLog

def _seq(prefix):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix)


@transaction.atomic
def approve_variation(var, user):
    """approve variation."""
    var = type(var).objects.select_for_update().get(pk=var.pk)
    if var.status == "approved":
        return var
    if var.status not in {"draft", "submitted"}:
        raise ValueError("Only draft/submitted variations can be approved.")
    var.status = "approved"
    var.approved_by = user
    var.save(update_fields=["status","approved_by"])
    AuditLog.objects.create(user=user, action="approve", module="contracts", record_reference=var.reference, description="Contract variation approved.")
    return var

@transaction.atomic
def approve_extension(ext, user):
    """approve extension."""
    ext = type(ext).objects.select_for_update().select_related("contract").get(pk=ext.pk)
    if ext.status == "approved":
        return ext
    if ext.status not in {"draft", "submitted"}:
        raise ValueError("Only draft/submitted extensions can be approved.")
    ext.status = "approved"
    ext.approved_by = user
    ext.save(update_fields=["status","approved_by"])
    ext.contract.end_date = ext.new_end_date
    ext.contract.save(update_fields=["end_date"])
    return ext

def calculate_performance(review):
    """calculate performance."""
    review.overall_score = (
        review.quality_score + review.delivery_score +
        review.compliance_score + review.responsiveness_score
    ) / Decimal("4")
    review.save(update_fields=["overall_score"])
    return review

@transaction.atomic
def certify_payment(cert, user):
    """certify payment."""
    cert = type(cert).objects.select_for_update().get(pk=cert.pk)
    if cert.status == "certified":
        return cert
    cert.certified_amount = cert.gross_amount - cert.retention_amount - cert.deductions_amount
    cert.status = "certified"
    cert.certified_by = user
    cert.save(update_fields=["certified_amount","status","certified_by"])
    return cert

@transaction.atomic
def close_contract(contract, user):
    """close contract."""
    if contract.remaining_value < Decimal("0.00"):
        raise ValueError("Contract has invalid remaining value.")
    open_claims = contract.claims.exclude(status__in=["settled","rejected"]).exists()
    open_disputes = contract.disputes.exclude(status__in=["resolved","closed"]).exists()
    if open_claims or open_disputes:
        raise ValueError("Open claims or disputes must be resolved before contract closure.")
    contract.status = "closed"
    contract.save(update_fields=["status"])
    AuditLog.objects.create(user=user, action="approve", module="contracts", record_reference=contract.reference, description="Contract closed.")
