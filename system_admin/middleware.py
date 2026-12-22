"""Module: middleware.
"""
from django.core.exceptions import PermissionDenied
from .models import UserSecurityProfile

class GifmisSecurityMiddleware:
    """GifmisSecurityMiddleware."""
    def __init__(self, get_response):
        """init."""
        self.get_response = get_response

    def __call__(self, request):
        """call."""
        user = getattr(request, "user", None)
        if user and user.is_authenticated:
            profile, _ = UserSecurityProfile.objects.get_or_create(user=user)
            if profile.account_locked and not request.path.startswith("/admin/logout"):
                raise PermissionDenied("Account locked. Contact a system administrator.")
        return self.get_response(request)
