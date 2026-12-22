"""Module: services.
"""
from workflow.services import create_approval_request
from django.db import transaction
from django.utils import timezone
from audit.models import AuditLog
from workflow.models import ApprovalRequest
from .models import VirementRequest, SupplementaryBudget


def create_audit(user, action, module, reference, description, previous=None, new=None, request=None):
    """create audit."""
    ip = None
    if request:
        ip = request.META.get("REMOTE_ADDR")
    AuditLog.objects.create(
        user=user,
        action=action,
        module=module,
        record_reference=reference,
        description=description,
        previous_value=previous,
        new_value=new,
        ip_address=ip,
    )


def submit_for_approval(obj, user, title, amount=None, assigned_to=None):
    """submit for approval."""
    return create_approval_request(
        module="budget",
        reference=obj.reference,
        title=title,
        submitted_by=user,
        assigned_to=assigned_to,
        amount=amount,
    )


@transaction.atomic
def approve_virement(virement, approver):
    """approve virement."""
    virement = VirementRequest.objects.select_for_update().get(pk=virement.pk)
    if virement.status == "approved":
        return virement
    if virement.status not in {"draft", "submitted"}:
        raise ValueError("Only draft/submitted virement requests can be approved.")
    virement.full_clean()
    source = type(virement.source_line).objects.select_for_update().get(pk=virement.source_line_id)
    destination = type(virement.destination_line).objects.select_for_update().get(pk=virement.destination_line_id)
    if source.pk == destination.pk:
        raise ValueError("Source and destination budget lines must be different.")
    if virement.amount <= 0:
        raise ValueError("Virement amount must be greater than zero.")
    # Ensure source has available funds for this transfer.
    if hasattr(source, "available_balance") and source.available_balance < virement.amount:
        raise ValueError("Insufficient available balance on source budget line.")
    source.virement_out += virement.amount
    destination.virement_in += virement.amount
    source.save(update_fields=["virement_out"])
    destination.save(update_fields=["virement_in"])
    virement.status = "approved"
    virement.approved_by = approver
    virement.save(update_fields=["status", "approved_by"])
    ApprovalRequest.objects.filter(reference=virement.reference, status="pending").update(
        status="approved", decided_at=timezone.now()
    )
    return virement


@transaction.atomic
def approve_supplementary(item, approver):
    """approve supplementary."""
    item = SupplementaryBudget.objects.select_for_update().get(pk=item.pk)
    if item.status == "approved":
        return item
    if item.status not in {"draft", "submitted"}:
        raise ValueError("Only draft/submitted supplementary budgets can be approved.")
    item.full_clean()
    line = type(item.budget_line).objects.select_for_update().get(pk=item.budget_line_id)
    if item.amount <= 0:
        raise ValueError("Supplementary amount must be greater than zero.")
    line.supplementary_amount += item.amount
    line.save(update_fields=["supplementary_amount"])
    item.status = "approved"
    item.approved_by = approver
    item.save(update_fields=["status", "approved_by"])
    ApprovalRequest.objects.filter(reference=item.reference, status="pending").update(
        status="approved", decided_at=timezone.now()
    )
    return item
