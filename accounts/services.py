"""Module: services.
"""
from decimal import Decimal
from django.core.exceptions import PermissionDenied
from django.contrib.auth.models import Group

def user_has_role(user, role_name):
    """
    Canonical GIFMIS role check.
    RoleProfile remains metadata around Django Group; authorization is resolved
    through the linked Django group to avoid parallel permission sources.
    """
    if getattr(user, "is_superuser", False):
        return True
    if not getattr(user, "is_authenticated", False):
        return False
    return user.groups.filter(name=role_name).exists()

def require_role(user, role_name):
    """require role."""
    if not user_has_role(user, role_name):
        raise PermissionDenied(f"Required GIFMIS role: {role_name}")
    return True

def approval_matrix_for(user, *, module, transaction_type, organization, amount=Decimal("0")):
    """
    Resolve the active approval matrix applicable to an MDA and amount.
    Organization-specific rules take precedence over Government-wide rules.
    """
    from system_admin.models import ApprovalMatrix
    qs = ApprovalMatrix.objects.filter(
        active=True,
        module=module,
        transaction_type=transaction_type,
        min_amount__lte=amount,
    ).filter(
        organization__in=[organization, None]
    ).order_by("-organization_id", "-min_amount")

    for rule in qs:
        if rule.max_amount is None or amount <= rule.max_amount:
            return rule
    return None

def require_approval_role(user, *, module, transaction_type, organization, amount, stage):
    """require approval role."""
    rule = approval_matrix_for(
        user,
        module=module,
        transaction_type=transaction_type,
        organization=organization,
        amount=amount,
    )
    if not rule:
        raise PermissionDenied("No active approval matrix is configured for this transaction.")
    role = {
        "maker": rule.maker_role,
        "checker": rule.checker_role,
        "approver": rule.approver_role,
    }.get(stage)
    if not role:
        raise PermissionDenied("Invalid approval stage.")
    if not user_has_role(user, role.django_group.name):
        raise PermissionDenied(f"You are not authorized for the {stage} stage.")
    return rule
