"""Module: services.
"""
import hashlib
from datetime import timedelta
from django.db import transaction, models
from django.utils import timezone
from django.contrib.auth.models import Group
from .models import (
    WorkflowDefinition, WorkflowStep, WorkflowInstance, WorkflowTask,
    WorkflowHistory, Delegation, ElectronicApproval
)
from system_admin.models import Notification, RoleProfile

def _instance_ref(module, tx_ref):
    """instance ref."""
    return f"WF-{module.upper()}-{tx_ref}"

def _eligible_steps(workflow, amount):
    """eligible steps."""
    steps = []
    for step in workflow.steps.filter(active=True).order_by("sequence"):
        if amount < step.min_amount:
            continue
        if step.max_amount is not None and amount > step.max_amount:
            continue
        steps.append(step)
    return steps

def _users_for_role(role):
    """users for role."""
    return role.django_group.user_set.filter(is_active=True)

def _active_delegate(user, role):
    """active delegate."""
    now = timezone.now()
    return Delegation.objects.filter(
        delegator=user, role=role, status="active",
        start_date__lte=now, end_date__gte=now
    ).select_related("delegate").first()

def _assign_task(task):
    """assign task."""
    users = list(_users_for_role(task.assigned_role))
    if len(users) == 1:
        candidate = users[0]
        delegation = _active_delegate(candidate, task.assigned_role)
        if delegation:
            task.delegated_from = candidate
            task.assigned_user = delegation.delegate
            task.status = "pending"
        else:
            task.assigned_user = candidate
        task.save(update_fields=["assigned_user","delegated_from","status"])
    return task

@transaction.atomic
def start_workflow(*, workflow_code, module, transaction_type, transaction_reference,
                   initiated_by, amount=0, organization=None):
    """start workflow."""
    workflow = WorkflowDefinition.objects.get(code=workflow_code, active=True)
    steps = _eligible_steps(workflow, amount)
    if not steps:
        raise ValueError("No workflow steps apply to this transaction amount.")

    ref = _instance_ref(module, transaction_reference)
    instance, created = WorkflowInstance.objects.get_or_create(
        reference=ref,
        defaults={
            "workflow":workflow,
            "module":module,
            "transaction_type":transaction_type,
            "transaction_reference":transaction_reference,
            "organization":organization,
            "amount":amount,
            "initiated_by":initiated_by,
            "current_step":steps[0],
            "status":"in_progress",
        }
    )
    if not created:
        return instance

    first = steps[0]
    task = WorkflowTask.objects.create(
        instance=instance,
        step=first,
        assigned_role=first.role,
        due_at=timezone.now()+timedelta(hours=first.sla_hours),
    )
    _assign_task(task)
    WorkflowHistory.objects.create(
        instance=instance, task=task, action="submitted",
        action_by=initiated_by, comments="Workflow initiated."
    )
    for user in _users_for_role(first.role):
        Notification.objects.create(
            recipient=user, notification_type="approval",
            title=f"Approval required: {transaction_reference}",
            message=f"{transaction_type} requires your action.",
            module=module, transaction_reference=transaction_reference
        )
    return instance

def can_act(task, user):
    """can act."""
    if task.status != "pending":
        return False
    if task.assigned_user_id:
        return task.assigned_user_id == user.id
    return user.groups.filter(pk=task.assigned_role.django_group_id).exists()

def _approval_hash(instance, task, user, decision, comments):
    """approval hash."""
    raw = f"{instance.reference}|{task.pk}|{user.pk}|{decision}|{comments}|{timezone.now().isoformat()}"
    return hashlib.sha256(raw.encode()).hexdigest()

@transaction.atomic
def act_on_task(task, user, decision, comments="", request=None):
    """act on task."""
    task = WorkflowTask.objects.select_for_update().select_related("instance", "step", "assigned_role").get(pk=task.pk)
    instance = WorkflowInstance.objects.select_for_update().get(pk=task.instance_id)
    task.instance = instance
    if decision not in {"approved","rejected","returned"}:
        raise ValueError("Invalid workflow decision.")
    if task.status != "pending":
        raise ValueError("This workflow task has already been actioned.")
    if instance.status not in {"submitted", "in_progress"}:
        raise ValueError("This workflow instance is not active.")
    if not can_act(task, user):
        raise PermissionError("You are not authorized to act on this task.")
    if instance.initiated_by_id == user.id and not getattr(user, "is_superuser", False):
        raise PermissionError("Initiator cannot action their own workflow task (SoD).")

    now = timezone.now()
    task.status = decision if decision != "returned" else "returned"
    task.acted_at = now
    task.action_by = user
    task.comments = comments
    task.save(update_fields=["status","acted_at","action_by","comments"])

    ElectronicApproval.objects.create(
        instance=task.instance,
        task=task,
        approved_by=user,
        decision=decision,
        statement="Electronic workflow decision recorded in GIFMIS",
        ip_address=(request.META.get("REMOTE_ADDR") if request else None),
        user_agent=(request.META.get("HTTP_USER_AGENT","") if request else ""),
        approval_hash=_approval_hash(task.instance, task, user, decision, comments),
    )
    WorkflowHistory.objects.create(
        instance=task.instance, task=task, action=decision,
        action_by=user, comments=comments
    )

    instance = task.instance
    if decision == "rejected":
        instance.status = "rejected"
        instance.completed_at = now
        instance.save(update_fields=["status","completed_at"])
        return instance

    if decision == "returned":
        instance.status = "returned"
        instance.completed_at = None
        instance.save(update_fields=["status","completed_at"])
        Notification.objects.create(
            recipient=instance.initiated_by, notification_type="warning",
            title=f"Returned for correction: {instance.transaction_reference}",
            message=comments or "Transaction returned for correction.",
            module=instance.module, transaction_reference=instance.transaction_reference
        )
        return instance

    steps = _eligible_steps(instance.workflow, instance.amount)
    current_idx = next((i for i,s in enumerate(steps) if s.pk == task.step_id), None)
    if current_idx is None or current_idx == len(steps)-1:
        instance.status = "approved"
        instance.current_step = None
        instance.completed_at = now
        instance.save(update_fields=["status","current_step","completed_at"])
        Notification.objects.create(
            recipient=instance.initiated_by, notification_type="info",
            title=f"Approved: {instance.transaction_reference}",
            message="Workflow completed successfully.",
            module=instance.module, transaction_reference=instance.transaction_reference
        )
        return instance

    next_step = steps[current_idx+1]
    next_task = WorkflowTask.objects.create(
        instance=instance,
        step=next_step,
        assigned_role=next_step.role,
        due_at=now+timedelta(hours=next_step.sla_hours),
    )
    _assign_task(next_task)
    instance.current_step = next_step
    instance.status = "in_progress"
    instance.save(update_fields=["current_step","status"])

    for u in _users_for_role(next_step.role):
        Notification.objects.create(
            recipient=u, notification_type="approval",
            title=f"Approval required: {instance.transaction_reference}",
            message=f"Step '{next_step.name}' requires your action.",
            module=instance.module, transaction_reference=instance.transaction_reference
        )
    return instance

def my_tasks(user):
    """my tasks."""
    role_ids = RoleProfile.objects.filter(django_group__user=user, active=True).values_list("id", flat=True)
    return WorkflowTask.objects.filter(
        status="pending"
    ).filter(
        models.Q(assigned_user=user) | models.Q(assigned_user__isnull=True, assigned_role_id__in=role_ids)
    ).select_related("instance","step","assigned_role").order_by("due_at","created_at")

def refresh_delegations():
    """refresh delegations."""
    now = timezone.now()
    Delegation.objects.filter(status="active", end_date__lt=now).update(status="expired")

def escalate_overdue_tasks():
    """escalate overdue tasks."""
    now = timezone.now()
    count = 0
    for task in WorkflowTask.objects.filter(status="pending", due_at__lt=now).select_related("instance","step"):
        rule = task.step.escalation_rules.filter(active=True).first()
        if not rule:
            continue
        for user in _users_for_role(rule.escalate_to_role):
            Notification.objects.get_or_create(
                recipient=user,
                notification_type="warning",
                title=f"Overdue workflow task: {task.instance.transaction_reference}",
                message=f"Task '{task.step.name}' is overdue.",
                module=task.instance.module,
                transaction_reference=task.instance.transaction_reference,
            )
        count += 1
    return count
