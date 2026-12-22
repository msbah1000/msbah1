"""Module: security.
"""
from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from .models import UserSecurityProfile

def security_profile_for(user):
    """security profile for."""
    profile, _ = UserSecurityProfile.objects.get_or_create(user=user)
    return profile

def require_unlocked(view_func):
    """require unlocked."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        """wrapper."""
        if request.user.is_authenticated:
            profile = security_profile_for(request.user)
            if profile.account_locked:
                raise PermissionDenied("This account is locked.")
        return view_func(request, *args, **kwargs)
    return wrapper

def require_mfa_ready(view_func):
    """require mfa ready."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        """wrapper."""
        if request.user.is_authenticated:
            profile = security_profile_for(request.user)
            if profile.mfa_required and not profile.mfa_enrolled:
                raise PermissionDenied("MFA enrollment is required before accessing this function.")
        return view_func(request, *args, **kwargs)
    return wrapper
