"""Module: views.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import RiskForm, AuditPlanForm, AuditEngagementForm, AuditFindingForm, CorrectiveActionForm, AnomalyRuleForm
from .models import Risk, AuditPlan, AuditEngagement, AuditFinding, CorrectiveAction, AnomalyRule, AnomalyAlert
from .services import _seq, run_anomaly_scan, flag_overdue_actions

@login_required
def dashboard(request):
    """dashboard."""
    flag_overdue_actions()
    return render(request, "audit_compliance/dashboard.html", {
        "open_risks": Risk.objects.exclude(status="closed").count(),
        "high_risks": Risk.objects.filter(residual_level__in=["high","critical"]).exclude(status="closed").count(),
        "engagements": AuditEngagement.objects.exclude(status__in=["completed","cancelled"]).count(),
        "open_findings": AuditFinding.objects.exclude(status__in=["resolved","closed"]).count(),
        "overdue_actions": CorrectiveAction.objects.filter(status="overdue").count(),
        "open_alerts": AnomalyAlert.objects.filter(status__in=["open","investigating","confirmed"]).count(),
        "recent_alerts": AnomalyAlert.objects.select_related("rule","organization")[:8],
    })

@login_required
def risk_list(request):
    """risk list."""
    return render(request, "audit_compliance/risk_list.html", {"items":Risk.objects.select_related("organization")})

@login_required
def risk_create(request):
    """risk create."""
    form = RiskForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("RSK")
        item.created_by = request.user
        item.full_clean()
        item.save()
        messages.success(request, f"Risk {item.reference} created.")
        return redirect("audit_compliance:risk_list")
    return render(request, "audit_compliance/simple_form.html", {"form":form,"title":"New Risk"})

@login_required
def plan_list(request):
    """plan list."""
    return render(request, "audit_compliance/plan_list.html", {"items":AuditPlan.objects.select_related("fiscal_year")})

@login_required
def plan_create(request):
    """plan create."""
    form = AuditPlanForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("AUP", item.fiscal_year)
        item.prepared_by = request.user
        item.save()
        messages.success(request, f"Audit plan {item.reference} created.")
        return redirect("audit_compliance:plan_list")
    return render(request, "audit_compliance/simple_form.html", {"form":form,"title":"New Audit Plan"})

@login_required
def engagement_list(request):
    """engagement list."""
    return render(request, "audit_compliance/engagement_list.html", {"items":AuditEngagement.objects.select_related("plan","organization","lead_auditor")})

@login_required
def engagement_create(request):
    """engagement create."""
    form = AuditEngagementForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("AUE", item.plan.fiscal_year)
        item.full_clean()
        item.save()
        messages.success(request, f"Audit engagement {item.reference} created.")
        return redirect("audit_compliance:engagement_list")
    return render(request, "audit_compliance/simple_form.html", {"form":form,"title":"New Audit Engagement"})

@login_required
def finding_list(request):
    """finding list."""
    return render(request, "audit_compliance/finding_list.html", {"items":AuditFinding.objects.select_related("engagement")})

@login_required
def finding_create(request):
    """finding create."""
    form = AuditFindingForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("FND", item.engagement.plan.fiscal_year)
        item.created_by = request.user
        item.save()
        messages.success(request, f"Finding {item.reference} created.")
        return redirect("audit_compliance:finding_list")
    return render(request, "audit_compliance/simple_form.html", {"form":form,"title":"New Audit Finding"})

@login_required
def action_list(request):
    """action list."""
    flag_overdue_actions()
    return render(request, "audit_compliance/action_list.html", {"items":CorrectiveAction.objects.select_related("finding")})

@login_required
def action_create(request):
    """action create."""
    form = CorrectiveActionForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("CAP")
        item.save()
        messages.success(request, f"Corrective action {item.reference} created.")
        return redirect("audit_compliance:action_list")
    return render(request, "audit_compliance/simple_form.html", {"form":form,"title":"New Corrective Action"})

@login_required
def rule_list(request):
    """rule list."""
    return render(request, "audit_compliance/rule_list.html", {"items":AnomalyRule.objects.all()})

@login_required
def rule_create(request):
    """rule create."""
    form = AnomalyRuleForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Anomaly rule created.")
        return redirect("audit_compliance:rule_list")
    return render(request, "audit_compliance/simple_form.html", {"form":form,"title":"New Anomaly Rule"})

@login_required
def alert_list(request):
    """alert list."""
    return render(request, "audit_compliance/alert_list.html", {"items":AnomalyAlert.objects.select_related("rule","organization","assigned_to")[:1000]})

@login_required
def scan(request):
    """scan."""
    if request.method == "POST":
        count = run_anomaly_scan(request.user)
        messages.success(request, f"Anomaly scan completed. {count} new alert(s) created.")
    return redirect("audit_compliance:alert_list")

@login_required
def resolve_alert(request, pk):
    """resolve alert."""
    item = get_object_or_404(AnomalyAlert, pk=pk)
    if request.method == "POST":
        item.status = "resolved"
        item.resolved_at = timezone.now()
        item.save(update_fields=["status","resolved_at"])
        messages.success(request, "Alert resolved.")
    return redirect("audit_compliance:alert_list")
