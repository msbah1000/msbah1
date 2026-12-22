"""Module: tenancy."""
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from contextvars import ContextVar

_current_user = ContextVar('gifmis_current_user', default=None)

PAYMENT_CENTRE_BE_CODE = "00"   # BE 00 = Central Payment Centre (Treasury) - where govt payments are processed
AGD_ORG_CODE = "03"             # AGD = Accountant General's Department, sub-department under Finance (org code 03)
MDA_BE_CODES = {f"{i:02d}" for i in range(1, 37) if f"{i:02d}" not in {"26", "28", "30", "32"}}

def user_organization(user):
    """user organization."""
    if not getattr(user, "is_authenticated", False):
        return None
    return getattr(user, "organization", None)

def user_be_code(user):
    """user be code - walks up parent chain to find nearest BE code."""
    org = user_organization(user)
    if not org:
        return None
    current = org
    while current and not current.be_code:
        current = current.parent
    return current.be_code if current else None

def is_system_admin(user):
    """System admin can access all MDAs (global/government-wide access)."""
    if getattr(user, "is_superuser", False):
        return True
    try:
        from accounts.services import user_has_role
        return user_has_role(user, "System Admin") or user_has_role(user, "system_admin")
    except Exception:
        return False


def is_agd_user(user):
    """is agd user - true if user's org IS AGD department or is under AGD."""
    if is_system_admin(user):
        return True
    org = user_organization(user)
    if not org:
        return False
    current = org
    while current:
        if current.code == AGD_ORG_CODE or current.name == "Accountant General's Department":
            return True
        current = current.parent
    return False

def is_payment_centre_user(user):
    """is payment centre user - true if user's org IS BE 00 or is under BE 00."""
    if is_system_admin(user):
        return True
    org = user_organization(user)
    if not org:
        return False
    current = org
    while current:
        if current.be_code == PAYMENT_CENTRE_BE_CODE or current.is_payment_centre:
            return True
        current = current.parent
    return False

def is_mda_user(user):
    """is mda user - true only if user's org ITSELF has a BE code (not inherited from parent)."""
    org = user_organization(user)
    if not org or not org.be_code:
        return False
    return bool(org.be_code in MDA_BE_CODES)

def require_tenant(user):
    """require tenant - returns the user's actual org, validated to have a BE ancestor."""
    if is_system_admin(user):
        return None
    org = user_organization(user)
    if not org:
        raise PermissionDenied("Your GIFMIS user account is not assigned to a Business Entity / ministry.")
    # Validate that the org or an ancestor has a BE code (BE 00-36)
    current = org
    while current and not current.be_code:
        current = current.parent
    if not current or not current.be_code:
        raise PermissionDenied("Your ministry/organization does not yet have a GIFMIS Business Entity (BE) code.")
    return org  # Return the actual user's org for row-level filtering

def tenant_queryset(queryset, user, organization_field="organization", allow_payment_centre_all=False):
    """
    Row-level application scoping for function-based views.

    Superusers can see all.
    BE 00 (Payment Centre) can see all ONLY when allow_payment_centre_all=True.
    MDA users and sub-org users see only records belonging to their own organization.
    """
    if is_system_admin(user):
        return queryset
    org = require_tenant(user)
    if allow_payment_centre_all and is_payment_centre_user(user):
        return queryset
    return queryset.filter(**{organization_field: org})

def tenant_get_object_or_404(queryset, user, organization_field="organization", allow_payment_centre_all=False, **kwargs):
    """tenant get object or 404."""
    return get_object_or_404(
        tenant_queryset(queryset, user, organization_field=organization_field, allow_payment_centre_all=allow_payment_centre_all),
        **kwargs
    )

def ensure_same_tenant(user, organization, allow_payment_centre=False):
    """ensure same tenant."""
    if is_system_admin(user):
        return
    org = require_tenant(user)
    if allow_payment_centre and is_payment_centre_user(user):
        return
    if organization.pk != org.pk:
        raise PermissionDenied("You are not allowed to access another Government Business Entity.")

def force_instance_tenant(instance, user, field="organization"):
    """
    Force new MDA-created records to the user's own organization.
    Central superusers are not forced.
    """
    if is_system_admin(user):
        return instance
    org = require_tenant(user)
    setattr(instance, field, org)
    return instance

def restrict_organization_field(form, user, field_name="organization", include_agd=False):
    """
    Prevent MDA users from changing a form to another ministry.
    """
    if field_name not in form.fields or is_system_admin(user):
        return form
    org = require_tenant(user)
    form.fields[field_name].queryset = form.fields[field_name].queryset.filter(pk=org.pk)
    form.fields[field_name].initial = org.pk
    return form

def has_group(user, group_name):
    """has group."""
    # Backward-compatible alias. New code should use accounts.services.user_has_role.
    from accounts.services import user_has_role
    return user_has_role(user, group_name)


def set_current_user(user):
    """set current user."""
    return _current_user.set(user)

def reset_current_user(token):
    """reset current user."""
    _current_user.reset(token)

def get_current_user():
    """get current user."""
    return _current_user.get()

def tenant_model(model, user, organization_field="organization", allow_payment_centre_all=False):
    """tenant model."""
    return tenant_queryset(
        model.objects.all(),
        user,
        organization_field=organization_field,
        allow_payment_centre_all=allow_payment_centre_all,
    )
