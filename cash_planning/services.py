"""Module: services.
"""
from workflow.services import create_approval_request
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from audit.models import AuditLog
from workflow.models import ApprovalRequest

def _seq(prefix, fiscal_year=None):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix, fiscal_year=fiscal_year)


def recalc_cash_plan(plan):
    """recalc cash plan."""
    total = (
        plan.planned_recurrent + plan.planned_development + plan.planned_payroll +
        plan.planned_debt_service + plan.planned_other
    )
    plan.total_required = total
    plan.save(update_fields=["total_required"])
    return plan

@transaction.atomic
def submit_cash_plan(plan, user):
    """submit cash plan."""
    plan = type(plan).objects.select_for_update().get(pk=plan.pk)
    if plan.status == "submitted":
        return plan
    if plan.status != "draft":
        raise ValueError("Only draft cash plans can be submitted.")
    recalc_cash_plan(plan)
    monthly = plan.months.aggregate(v=Sum("amount"))["v"] or Decimal("0.00")
    if monthly and monthly != plan.total_required:
        raise ValueError("Monthly cash plan total must equal quarterly total requirement.")
    plan.status = "submitted"
    plan.save(update_fields=["status"])
    create_approval_request(
        module="cash_planning",
        reference=plan.reference,
        title=f"Cash Plan {plan.organization} Q{plan.quarter}",
        submitted_by=user,
        amount=plan.total_required
    )
    return plan

@transaction.atomic
def approve_cash_plan(plan, user):
    """approve cash plan."""
    plan = type(plan).objects.select_for_update().get(pk=plan.pk)
    if plan.status == "approved":
        return plan
    if plan.status != "submitted":
        raise ValueError("Only submitted cash plans can be approved.")
    if plan.prepared_by_id == user.id and not getattr(user, "is_superuser", False):
        raise ValueError("Cash plan preparer cannot approve own plan.")
    plan.status = "approved"
    plan.approved_by = user
    plan.save(update_fields=["status","approved_by"])
    ApprovalRequest.objects.filter(reference=plan.reference, status="pending").update(
        status="approved", decided_at=timezone.now()
    )
    AuditLog.objects.create(
        user=user, action="approve", module="cash_planning",
        record_reference=plan.reference, description="Cash plan approved."
    )
    return plan

@transaction.atomic
def submit_warrant(warrant, user):
    """submit warrant."""
    warrant = type(warrant).objects.select_for_update().select_related("cash_plan").get(pk=warrant.pk)
    if warrant.status == "submitted":
        return warrant
    if warrant.status != "draft":
        raise ValueError("Only draft warrants can be submitted.")
    if warrant.cash_plan.status != "approved":
        raise ValueError("Cash plan must be approved before warrant submission.")
    warrant.status = "submitted"
    warrant.save(update_fields=["status"])
    create_approval_request(
        module="cash_planning",
        reference=warrant.reference,
        title=f"Cash Warrant {warrant.organization} Q{warrant.quarter}",
        submitted_by=user,
        amount=warrant.amount_requested
    )
    return warrant

@transaction.atomic
def approve_warrant(warrant, user):
    """approve warrant."""
    warrant = type(warrant).objects.select_for_update().get(pk=warrant.pk)
    if warrant.status == "approved":
        return warrant
    if warrant.status != "submitted":
        raise ValueError("Only submitted warrants can be approved.")
    warrant.amount_approved = warrant.amount_requested
    warrant.status = "approved"
    warrant.approved_by = user
    warrant.approved_at = timezone.now()
    warrant.save(update_fields=["amount_approved","status","approved_by","approved_at"])
    ApprovalRequest.objects.filter(reference=warrant.reference, status="pending").update(
        status="approved", decided_at=timezone.now()
    )
    return warrant

@transaction.atomic
def release_monthly_limit(release, user):
    """release monthly limit."""
    release = type(release).objects.select_for_update().select_related("warrant").get(pk=release.pk)
    if release.status == "released":
        return release
    release.full_clean()
    allocations_total = release.allocations.aggregate(v=Sum("amount"))["v"] or Decimal("0.00")
    if allocations_total != release.amount:
        raise ValueError("Budget-line allocations must equal monthly release amount.")
    warrant = type(release.warrant).objects.select_for_update().get(pk=release.warrant_id)
    if release.amount > warrant.unreleased_balance:
        raise ValueError("Release exceeds warrant unreleased balance.")
    release.status = "released"
    release.released_by = user
    release.release_date = timezone.now().date()
    release.save(update_fields=["status","released_by","release_date"])
    warrant.amount_released += release.amount
    warrant.status = "released" if warrant.amount_released >= warrant.amount_approved else "approved"
    warrant.released_at = timezone.now()
    warrant.save(update_fields=["amount_released","status","released_at"])
    AuditLog.objects.create(
        user=user, action="approve", module="cash_planning",
        record_reference=release.reference,
        description=f"Monthly cash release of D{release.amount} implemented."
    )
    return release

def approve_forecast(forecast, user):
    """approve forecast."""
    forecast.full_clean()
    forecast.status = "approved"
    forecast.approved_by = user
    forecast.save(update_fields=["status","approved_by"])
    return forecast

def approve_tsa_decision(decision, user):
    """approve tsa decision."""
    decision.full_clean()
    decision.status = "approved"
    decision.approved_by = user
    decision.save(update_fields=["status","approved_by"])
    return decision
