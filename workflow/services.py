"""Module: services.
"""
from django.db import transaction
from django.utils import timezone
from .models import ApprovalRequest

@transaction.atomic
def create_approval_request(*, module, reference, title, submitted_by, amount=None, assigned_to=None, organization=None, transaction_type=None):
    """
    Compatibility facade for legacy callers.

    It always creates the legacy ApprovalRequest queue entry so current screens
    continue to work. If a matching active WorkflowDefinition exists, it also
    creates a workflow-engine instance. New development should call this service
    instead of ApprovalRequest.objects.create() directly.
    """
    legacy = ApprovalRequest.objects.create(
        module=module,
        reference=reference,
        title=title,
        submitted_by=submitted_by,
        assigned_to=assigned_to,
        amount=amount,
    )

    try:
        from workflow_engine.models import WorkflowDefinition, WorkflowInstance
        from workflow_engine.services import start_workflow

        tx_type = transaction_type or module
        definition = WorkflowDefinition.objects.filter(
            active=True,
            module=module,
            transaction_type=tx_type,
        ).first()
        if definition:
            org = organization or getattr(submitted_by, "organization", None)
            start_workflow(
                workflow_code=definition.code,
                module=module,
                transaction_type=tx_type,
                transaction_reference=reference,
                organization=org,
                amount=amount or 0,
                initiated_by=submitted_by,
            )
    except Exception:
        # Compatibility queue must continue to function during phased migration
        # to the canonical workflow engine. Failures here should be monitored,
        # not break the originating financial transaction.
        pass

    return legacy
