"""Module: services.
"""
from workflow.services import create_approval_request
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from workflow.models import ApprovalRequest
from audit.models import AuditLog

def _seq(prefix, fiscal_year=None):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix, fiscal_year=fiscal_year)


def recalc_submission(sub):
    """recalc submission."""
    recurrent = sub.lines.aggregate(v=Sum("recurrent_amount"))["v"] or Decimal("0.00")
    development = sub.lines.aggregate(v=Sum("development_amount"))["v"] or Decimal("0.00")
    sub.recurrent_request = recurrent
    sub.development_request = development
    sub.total_request = recurrent + development
    sub.save(update_fields=["recurrent_request","development_request","total_request"])
    return sub

@transaction.atomic
def submit_budget(sub, user):
    """submit budget."""
    sub = type(sub).objects.select_for_update().get(pk=sub.pk)
    if sub.status == "submitted":
        return sub
    if sub.status != "draft":
        raise ValueError("Only draft budget submissions can be submitted.")
    recalc_submission(sub)
    if sub.total_request <= 0:
        raise ValueError("Budget submission has no requested amount.")
    sub.status = "submitted"
    sub.submitted_at = timezone.now()
    sub.save(update_fields=["status","submitted_at"])
    create_approval_request(
        module="budget_preparation", reference=sub.reference,
        title=f"Budget Submission {sub.organization}",
        submitted_by=user, amount=sub.total_request
    )
    AuditLog.objects.create(
        user=user, action="update", module="budget_preparation",
        record_reference=sub.reference, description="Budget submission submitted."
    )
    return sub

def recommend_negotiation(neg, user):
    """recommend negotiation."""
    sub = neg.submission
    sub.status = "recommended"
    sub.save(update_fields=["status"])
    AuditLog.objects.create(
        user=user, action="approve", module="budget_preparation",
        record_reference=neg.reference,
        description=f"Budget negotiation recommended D{neg.recommended_amount}."
    )

@transaction.atomic
def approve_virement(virement, user):
    """approve virement."""
    virement = type(virement).objects.select_for_update().select_related("from_budget_line","to_budget_line").get(pk=virement.pk)
    if virement.status == "approved":
        return virement
    if virement.status not in {"draft", "submitted"}:
        raise ValueError("Only draft/submitted virements can be approved.")
    src = type(virement.from_budget_line).objects.select_for_update().get(pk=virement.from_budget_line_id)
    dst = type(virement.to_budget_line).objects.select_for_update().get(pk=virement.to_budget_line_id)
    src_amount = getattr(src, "approved_amount", Decimal("0.00"))
    dst_amount = getattr(dst, "approved_amount", Decimal("0.00"))
    if virement.amount <= 0:
        raise ValueError("Virement amount must be greater than zero.")
    if virement.amount > src_amount:
        raise ValueError("Virement exceeds source approved budget.")
    src.approved_amount = src_amount - virement.amount
    dst.approved_amount = dst_amount + virement.amount
    src.save(update_fields=["approved_amount"])
    dst.save(update_fields=["approved_amount"])
    virement.status = "approved"
    virement.approved_by = user
    virement.save(update_fields=["status","approved_by"])
    return virement

def publish_estimate_book(book):
    """publish estimate book."""
    act = book.cycle.appropriation_act
    recurrent = act.lines.aggregate(v=Sum("recurrent_amount"))["v"] or Decimal("0.00")
    development = act.lines.aggregate(v=Sum("development_amount"))["v"] or Decimal("0.00")
    book.total_recurrent = recurrent
    book.total_development = development
    book.total_budget = recurrent + development
    book.save(update_fields=["total_recurrent","total_development","total_budget"])
    return book
