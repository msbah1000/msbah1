"""Module: context processors.
"""
from .tenancy import user_organization, user_be_code, is_agd_user

def tenant_context(request):
    """tenant context."""
    user = getattr(request, "user", None)
    if not user or not getattr(user, "is_authenticated", False):
        return {}
    org = user_organization(user)
    return {
        "current_be": org,
        "current_be_code": user_be_code(user),
        "current_user_is_agd": is_agd_user(user),
    }
