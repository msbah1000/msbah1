"""Module: services.
"""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from core.sequences import next_reference
from .models import ControlException, ControlRule, SegregationOfDutiesRule


def enforce_distinct_users(first_user, second_user, message):
    """enforce distinct users."""
    if first_user and second_user and first_user.pk == second_user.pk:
        raise ValidationError(message)


def enforce_sod(*, module, transaction_type, role_users):
    """enforce sod."""
    rules = SegregationOfDutiesRule.objects.filter(
        module=module,
        transaction_type=transaction_type,
        active=True,
        same_user_forbidden=True,
    )
    for rule in rules:
        first = role_users.get(rule.first_role)
        second = role_users.get(rule.second_role)
        if first and second and first.pk == second.pk:
            raise ValidationError(
                rule.message
                or f"Segregation of duties violation: {rule.first_role} and "
                   f"{rule.second_role} must be different users."
            )
    return True


def create_control_exception(
    *,
    rule_code=None,
    organization=None,
    module,
    transaction_type="",
    transaction_reference="",
    severity="warning",
    title,
    description,
    detected_by="system",
):
    """create control exception."""
    rule = None
    if rule_code:
        rule = ControlRule.objects.filter(code=rule_code, active=True).first()
        if rule:
            severity = rule.severity

    return ControlException.objects.create(
        reference=next_reference("CTRL"),
        rule=rule,
        organization=organization,
        module=module,
        transaction_type=transaction_type,
        transaction_reference=transaction_reference,
        severity=severity,
        title=title,
        description=description,
        detected_by=detected_by,
    )


@transaction.atomic
def resolve_exception(exception, user, resolution, waive=False):
    """resolve exception."""
    if not resolution or not resolution.strip():
        raise ValidationError("Resolution comments are required.")

    exception.status = "waived" if waive else "resolved"
    exception.resolution = resolution
    exception.resolved_by = user
    exception.resolved_at = timezone.now()
    exception.save(
        update_fields=["status", "resolution", "resolved_by", "resolved_at"]
    )
    return exception
