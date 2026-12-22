"""Module: middleware.
"""
from .tenancy import (
    user_organization, user_be_code, is_agd_user,
    set_current_user, reset_current_user
)

class TenantContextMiddleware:
    """
    Attaches the signed-in user's Government Business Entity to every request and
    exposes the current user to the tenancy write-guard signal.
    """
    def __init__(self, get_response):
        """init."""
        self.get_response = get_response

    def __call__(self, request):
        """call."""
        user = getattr(request, "user", None)
        token = set_current_user(user)
        try:
            if user and getattr(user, "is_authenticated", False):
                request.tenant_organization = user_organization(user)
                request.be_code = user_be_code(user)
                request.is_agd_user = is_agd_user(user)
            else:
                request.tenant_organization = None
                request.be_code = None
                request.is_agd_user = False
            return self.get_response(request)
        finally:
            reset_current_user(token)
