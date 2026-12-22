"""Module: services.
"""
from django.db import transaction
from django.utils import timezone
from audit.models import AuditLog

def _seq(prefix, fiscal_year=None):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix, fiscal_year=fiscal_year)


def next_project_code():
    """next project code."""
    from .models import Project
    return f"PRJ-{timezone.now().year}-{Project.objects.count()+1:05d}"

@transaction.atomic
def receive_disbursement(disbursement, user):
    """receive disbursement."""
    if disbursement.status == "received":
        return
    acct = disbursement.bank_account
    acct.current_balance += disbursement.amount
    acct.save(update_fields=["current_balance"])
    disbursement.status = "received"
    if not disbursement.received_date:
        disbursement.received_date = timezone.now().date()
    disbursement.save(update_fields=["status","received_date"])
    AuditLog.objects.create(
        user=user, action="approve", module="projects",
        record_reference=disbursement.reference,
        description=f"Project disbursement received for {disbursement.project.project_code}."
    )
