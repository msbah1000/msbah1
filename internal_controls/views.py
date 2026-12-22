"""Module: views.
"""
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import render

from core.tenancy import is_agd_user
from .models import (
    ControlException, ControlRule, SegregationOfDutiesRule,
    ComplianceRequirement, ComplianceAssessment,
)


@login_required
def dashboard(request):
    """dashboard."""
    qs = ControlException.objects.select_related("organization", "rule", "assigned_to")

    if not (request.user.is_superuser or is_agd_user(request.user)):
        qs = qs.filter(organization=request.user.organization)

    open_qs = qs.filter(status__in=["open", "investigating"])

    return render(request, "internal_controls/dashboard.html", {
        "open_count": open_qs.count(),
        "block_count": open_qs.filter(severity="block").count(),
        "exception_count": open_qs.filter(severity="exception").count(),
        "warning_count": open_qs.filter(severity="warning").count(),
        "recent": open_qs[:20],
        "rules": ControlRule.objects.filter(active=True).count(),
        "sod_rules": SegregationOfDutiesRule.objects.filter(active=True).count(),
        "compliance_requirements": ComplianceRequirement.objects.filter(status="active").count(),
    })


@login_required
def exception_list(request):
    """exception list."""
    qs = ControlException.objects.select_related("organization", "rule", "assigned_to")
    if not (request.user.is_superuser or is_agd_user(request.user)):
        qs = qs.filter(organization=request.user.organization)
    status = request.GET.get("status", "")
    severity = request.GET.get("severity", "")
    if status:
        qs = qs.filter(status=status)
    if severity:
        qs = qs.filter(severity=severity)
    return render(request, "internal_controls/exception_list.html", {
        "items": qs, "selected_status": status, "selected_severity": severity
    })
