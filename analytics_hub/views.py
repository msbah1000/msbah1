"""Module: views.
"""
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from core.tenancy import is_agd_user
from .models import AnalyticsSnapshot,KPIResult
from .services import executive_summary

@login_required
def dashboard(request):
    """dashboard."""
    qs=AnalyticsSnapshot.objects.select_related("organization","fiscal_year")
    if not (request.user.is_superuser or is_agd_user(request.user)):
        qs=qs.filter(organization=request.user.organization)
    latest=qs.first()
    summary=executive_summary(latest) if latest else {}
    return render(request,"analytics_hub/dashboard.html",{
        "latest":latest,"summary":summary,"recent":qs[:10],
        "kpis":KPIResult.objects.filter(snapshot=latest).select_related("kpi") if latest else [],
    })
