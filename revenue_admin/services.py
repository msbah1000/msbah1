"""Module: services.
"""
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from audit.models import AuditLog

def _seq(prefix, fiscal_year=None):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix, fiscal_year=fiscal_year)


def issue_assessment(assessment, user):
    """issue assessment."""
    assessment.total_due = assessment.principal_amount + assessment.penalty_amount + assessment.interest_amount
    assessment.status = "issued"
    assessment.save(update_fields=["total_due","status"])
    AuditLog.objects.create(user=user, action="approve", module="revenue_admin", record_reference=assessment.reference, description="Tax assessment issued.")

@transaction.atomic
def allocate_payment(payment, assessment, amount, user):
    """allocate payment."""
    from .models import PaymentAllocation
    if amount <= 0:
        raise ValueError("Allocation amount must be greater than zero.")
    allocated = payment.allocations.aggregate(v=Sum("amount"))["v"] or Decimal("0.00")
    if allocated + amount > payment.amount:
        raise ValueError("Allocation exceeds payment amount.")
    if amount > assessment.outstanding_balance:
        raise ValueError("Allocation exceeds assessment outstanding balance.")
    PaymentAllocation.objects.create(payment=payment, assessment=assessment, amount=amount)
    assessment.amount_paid += amount
    assessment.status = "paid" if assessment.amount_paid >= assessment.total_due else "partially_paid"
    assessment.save(update_fields=["amount_paid","status"])
    payment.status = "allocated" if allocated + amount >= payment.amount else "received"
    payment.save(update_fields=["status"])
    payment.bank_account.current_balance += amount
    payment.bank_account.save(update_fields=["current_balance"])
    AuditLog.objects.create(user=user, action="approve", module="revenue_admin", record_reference=payment.reference, description=f"Revenue payment allocated to {assessment.reference}.")

def refresh_arrears():
    """refresh arrears."""
    from .models import TaxAssessment, RevenueArrear
    today = timezone.now().date()
    for a in TaxAssessment.objects.filter(status__in=["issued","partially_paid"], due_date__lt=today):
        a.status = "overdue"
        a.save(update_fields=["status"])
        RevenueArrear.objects.update_or_create(
            assessment=a,
            defaults={"arrear_date":a.due_date,"outstanding_amount":a.outstanding_balance,"aging_days":(today-a.due_date).days}
        )

def assess_customs(entry):
    """assess customs."""
    entry.total_due = entry.duty_amount + entry.vat_amount + entry.excise_amount + entry.other_charges
    entry.status = "assessed"
    entry.save(update_fields=["total_due","status"])
    return entry

def update_bank_reconciliation(item):
    """update bank reconciliation."""
    item.difference = item.bank_amount - item.system_amount
    item.status = "matched" if item.difference == 0 else "exception"
    item.save(update_fields=["difference","status"])
    return item
