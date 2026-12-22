"""Module: services.
"""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from audit.models import AuditLog
from .models import (
    AccessDelegation, PrivilegedAccessGrant,
    AccessReviewCampaign, AccessReviewItem,
)


def require_independent_approver(requester, approver):
    """require independent approver."""
    if requester and approver and requester.pk == approver.pk:
        raise ValidationError("Independent approval is required.")


@transaction.atomic
def approve_privileged_access(grant, approver):
    """approve privileged access."""
    require_independent_approver(grant.requested_by, approver)
    if grant.status != "requested":
        raise ValidationError("Only requested privileged access can be approved.")
    if grant.valid_to <= timezone.now():
        raise ValidationError("Privileged access request is already expired.")
    grant.status = "active" if grant.valid_from <= timezone.now() else "approved"
    grant.approved_by = approver
    grant.approved_at = timezone.now()
    grant.save(update_fields=["status","approved_by","approved_at"])
    AuditLog.objects.create(
        user=approver, action="approve", module="access_governance",
        record_reference=str(grant.pk),
        description=f"Privileged role {grant.role_name} approved for {grant.user}."
    )
    return grant


@transaction.atomic
def revoke_privileged_access(grant, user, reason):
    """revoke privileged access."""
    if not reason or not reason.strip():
        raise ValidationError("Revocation reason is required.")
    grant.status = "revoked"
    grant.revoked_by = user
    grant.revoked_at = timezone.now()
    grant.save(update_fields=["status","revoked_by","revoked_at"])
    AuditLog.objects.create(
        user=user, action="security", module="access_governance",
        record_reference=str(grant.pk),
        description=f"Privileged role {grant.role_name} revoked. Reason: {reason}"
    )
    return grant


def active_delegations_for(user):
    """active delegations for."""
    now = timezone.now()
    return AccessDelegation.objects.filter(
        delegate=user, status="active",
        starts_at__lte=now, ends_at__gte=now
    ).select_related("delegator","organization")


def build_access_review_items(campaign):
    """build access review items."""
    from accounts.models import User

    qs = User.objects.filter(is_active=True).select_related("organization").prefetch_related("groups")
    if campaign.organization_id:
        qs = qs.filter(organization=campaign.organization)

    created = 0
    for user in qs:
        group_names = list(user.groups.values_list("name", flat=True))
        _, was_created = AccessReviewItem.objects.get_or_create(
            campaign=campaign,
            user=user,
            defaults={
                "organization":user.organization,
                "current_roles":group_names,
                "current_groups":group_names,
                "privileged":user.is_superuser or user.is_staff,
            }
        )
        created += int(was_created)
    return created
