"""Module: services.
"""
from workflow.services import create_approval_request
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from .models import Commitment, CommitmentLiquidation, BudgetControlLog
from workflow.models import ApprovalRequest
from audit.models import AuditLog
from core.sequences import next_reference as _system_next_reference

def next_reference(prefix, fiscal_year):
    """next reference."""
    return _system_next_reference(document_type=prefix, fiscal_year=fiscal_year, organization=None, width=6)

def reserved_amount(budget_line, exclude_commitment=None):
    """reserved amount."""
    qs = Commitment.objects.filter(
        budget_line=budget_line,
        status__in=["approved","partially_liquidated"]
    )
    if exclude_commitment:
        qs = qs.exclude(pk=exclude_commitment.pk)
    total = qs.aggregate(v=Sum("amount"))["v"] or Decimal("0.00")
    liquidated = qs.aggregate(v=Sum("liquidated_amount"))["v"] or Decimal("0.00")
    return total - liquidated

def base_available_budget(budget_line):
    """base available budget."""
    revised = getattr(budget_line, "revised_budget", None)
    if callable(revised):
        revised = revised()
    if revised is None:
        revised = getattr(budget_line, "approved_amount", Decimal("0.00"))
    actual = getattr(budget_line, "actual_expenditure", Decimal("0.00"))
    if callable(actual):
        actual = actual()
    return Decimal(revised or 0) - Decimal(actual or 0) - reserved_amount(budget_line)

def check_budget(*, budget_line, amount, organization, user=None, transaction_type="commitment", transaction_reference="", exclude_commitment=None):
    """check budget."""
    amount = Decimal(amount)
    available = base_available_budget(budget_line)
    if exclude_commitment and exclude_commitment.status in {"approved","partially_liquidated"}:
        available += exclude_commitment.outstanding_amount
    passed = amount <= available
    BudgetControlLog.objects.create(
        organization=organization,
        budget_line=budget_line,
        transaction_type=transaction_type,
        transaction_reference=transaction_reference,
        requested_amount=amount,
        available_budget=available,
        result="passed" if passed else "failed",
        message="" if passed else f"Budget shortfall: {amount - available:,.2f}",
        checked_by=user,
    )
    return passed, available

@transaction.atomic
def submit_commitment(commitment, user):
    """submit commitment."""
    commitment = Commitment.objects.select_for_update().get(pk=commitment.pk)
    if commitment.status == "submitted":
        return commitment
    if commitment.status != "draft":
        raise ValueError("Only draft commitments can be submitted.")
    passed, available = check_budget(
        budget_line=commitment.budget_line,
        amount=commitment.amount,
        organization=commitment.organization,
        user=user,
        transaction_type="commitment_submission",
        transaction_reference=commitment.reference,
    )
    if not passed:
        raise ValueError(f"Insufficient budget. Available D{available:,.2f}.")
    commitment.status = "submitted"
    commitment.save(update_fields=["status"])
    create_approval_request(
        module="commitments",
        reference=commitment.reference,
        title=commitment.description,
        submitted_by=user,
        amount=commitment.amount,
    )
    AuditLog.objects.create(
        user=user, action="update", module="commitments",
        record_reference=commitment.reference,
        description="Commitment submitted for approval."
    )
    return commitment

@transaction.atomic
def approve_commitment(commitment, user):
    """approve commitment."""
    commitment = Commitment.objects.select_for_update().get(pk=commitment.pk)
    if commitment.status == "approved":
        return commitment
    if commitment.status not in {"draft", "submitted"}:
        raise ValueError("Only draft/submitted commitments can be approved.")
    budget_line = type(commitment.budget_line).objects.select_for_update().get(
        pk=commitment.budget_line_id
    )
    passed, available = check_budget(
        budget_line=budget_line,
        amount=commitment.amount,
        organization=commitment.organization,
        user=user,
        transaction_type="commitment_approval",
        transaction_reference=commitment.reference,
        exclude_commitment=commitment,
    )
    if not passed:
        raise ValueError(f"Budget control failed. Available D{available:,.2f}.")
    commitment.status = "approved"
    commitment.approved_by = user
    commitment.approved_at = timezone.now()
    commitment.save(update_fields=["status","approved_by","approved_at"])
    ApprovalRequest.objects.filter(reference=commitment.reference, status="pending").update(
        status="approved", decided_at=timezone.now()
    )
    AuditLog.objects.create(
        user=user, action="approve", module="commitments",
        record_reference=commitment.reference,
        description=f"Commitment approved for D{commitment.amount}."
    )
    return commitment

@transaction.atomic
def liquidate_commitment(commitment, amount, user, source_module="manual", source_reference="", remarks=""):
    """liquidate commitment."""
    commitment = Commitment.objects.select_for_update().get(pk=commitment.pk)
    amount = Decimal(amount)
    if commitment.status not in {"approved", "partially_liquidated"}:
        raise ValueError("Only approved commitments can be liquidated.")
    if amount <= 0 or amount > commitment.outstanding_amount:
        raise ValueError("Invalid liquidation amount.")
    ref = next_reference("LIQ", commitment.fiscal_year)
    liquidation = CommitmentLiquidation.objects.create(
        reference=ref, commitment=commitment, amount=amount,
        source_module=source_module, source_reference=source_reference,
        remarks=remarks, processed_by=user,
    )
    commitment.liquidated_amount += amount
    commitment.status = "liquidated" if commitment.liquidated_amount >= commitment.amount else "partially_liquidated"
    commitment.save(update_fields=["liquidated_amount","status"])
    AuditLog.objects.create(
        user=user, action="update", module="commitments",
        record_reference=commitment.reference,
        description=f"Commitment liquidated by D{amount} through {ref}."
    )
    return liquidation
