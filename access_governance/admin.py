"""Module: admin.
"""
from django.contrib import admin
from .models import (
    PrivilegedAccessGrant, AccessDelegation,
    AccessReviewCampaign, AccessReviewItem,
    LoginRiskEvent, AccessPolicy,
)

admin.site.register(PrivilegedAccessGrant)
admin.site.register(AccessDelegation)
admin.site.register(AccessReviewCampaign)
admin.site.register(AccessReviewItem)
admin.site.register(LoginRiskEvent)
admin.site.register(AccessPolicy)
