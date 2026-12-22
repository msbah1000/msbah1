"""Module: signals.
"""
from django.apps import apps
from django.core.exceptions import PermissionDenied
from django.db.models.signals import pre_save
from django.dispatch import receiver

from .tenancy import get_current_user, is_agd_user

AGD_SHARED_WRITE_MODELS = {
    "payables.paymentvoucher",   # AGD approves/authorizes MDA vouchers.
}

@receiver(pre_save)
def enforce_business_entity_write_isolation(sender, instance, **kwargs):
    """enforce business entity write isolation."""
    user = get_current_user()
    if not user or not getattr(user, "is_authenticated", False):
        return
    if getattr(user, "is_superuser", False):
        return

    # Only models with a direct organization field are handled here.
    try:
        sender._meta.get_field("organization")
    except Exception:
        return

    organization = getattr(instance, "organization", None)
    user_org = getattr(user, "organization", None)

    if not user_org or not getattr(user_org, "be_code", None):
        raise PermissionDenied("Your account is not assigned to a configured Government Business Entity.")

    model_label = sender._meta.label_lower

    if is_agd_user(user) and model_label in AGD_SHARED_WRITE_MODELS:
        return

    if organization and organization.pk != user_org.pk:
        raise PermissionDenied(
            f"Cross-tenant write blocked: your account belongs to BE {user_org.be_code}."
        )
