"""Module: views.
"""
from core.tenancy import tenant_model
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.db import models
from .forms import *
from .models import *
from .services import (
    _seq, recalc_cash_plan, submit_cash_plan, approve_cash_plan,
    submit_warrant, approve_warrant, release_monthly_limit,
    approve_forecast, approve_tsa_decision
)

@login_required
def dashboard(request):
    """dashboard."""
    plans = tenant_model(CashPlan, request.user, organization_field="organization").all()
    warrants = tenant_model(CashWarrant, request.user, organization_field="organization").all()
    forecasts = TreasuryCashForecast.objects.all()
    return render(request, "cash_planning/dashboard.html", {
        "plans": plans.count(),
        "approved_plans": plans.filter(status="approved").count(),
        "warrants": warrants.count(),
        "released": warrants.aggregate(v=models.Sum("amount_released"))["v"] or 0,
        "forecast_gap": sum((x.liquidity_gap for x in forecasts.filter(status="approved")), 0),
        "recent": warrants.select_related("organization","cash_plan")[:8],
    })

@login_required
def cash_plan_list(request):
    """cash plan list."""
    return render(request, "cash_planning/cash_plan_list.html", {"items":tenant_model(CashPlan, request.user, organization_field="organization").select_related("organization","fiscal_year")})

@login_required
def cash_plan_create(request):
    """cash plan create."""
    if request.method == "POST":
        form = CashPlanForm(request.POST)
        if form.is_valid():
            plan = form.save(commit=False)
            plan.reference = _seq("CPL", plan.fiscal_year)
            plan.prepared_by = request.user
            plan.total_required = (
                plan.planned_recurrent + plan.planned_development + plan.planned_payroll +
                plan.planned_debt_service + plan.planned_other
            )
            fs = CashPlanMonthFormSet(request.POST, instance=plan)
            if fs.is_valid():
                plan.save(); fs.save(); recalc_cash_plan(plan)
                messages.success(request, f"Cash plan {plan.reference} created.")
                return redirect("cash_planning:cash_plan_detail", pk=plan.pk)
        else:
            fs = CashPlanMonthFormSet(request.POST)
    else:
        form = CashPlanForm(); fs = CashPlanMonthFormSet()
    return render(request, "cash_planning/cash_plan_form.html", {"form":form,"formset":fs})

@login_required
def cash_plan_detail(request, pk):
    """cash plan detail."""
    return render(request, "cash_planning/cash_plan_detail.html", {"item":get_object_or_404(tenant_model(CashPlan, request.user, organization_field="organization"), pk=pk)})

@login_required
def cash_plan_submit(request, pk):
    """cash plan submit."""
    item = get_object_or_404(tenant_model(CashPlan, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            submit_cash_plan(item, request.user); messages.success(request, "Cash plan submitted.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("cash_planning:cash_plan_detail", pk=pk)

@login_required
def cash_plan_approve(request, pk):
    """cash plan approve."""
    item = get_object_or_404(tenant_model(CashPlan, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            approve_cash_plan(item, request.user); messages.success(request, "Cash plan approved.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("cash_planning:cash_plan_detail", pk=pk)

@login_required
def forecast_list(request):
    """forecast list."""
    return render(request, "cash_planning/forecast_list.html", {"items":TreasuryCashForecast.objects.select_related("period","fiscal_year")})

@login_required
def forecast_create(request):
    """forecast create."""
    form = TreasuryCashForecastForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("FCST", item.fiscal_year)
        item.prepared_by = request.user
        item.closing_cash = item.opening_cash + item.projected_inflows - item.projected_outflows
        try:
            item.full_clean(); item.save()
            messages.success(request, "Treasury cash forecast created.")
            return redirect("cash_planning:forecast_list")
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "cash_planning/simple_form.html", {"form":form,"title":"Treasury Cash Forecast"})

@login_required
def forecast_approve(request, pk):
    """forecast approve."""
    item = get_object_or_404(TreasuryCashForecast, pk=pk)
    if request.method == "POST":
        try:
            approve_forecast(item, request.user); messages.success(request, "Forecast approved.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("cash_planning:forecast_list")

@login_required
def warrant_list(request):
    """warrant list."""
    return render(request, "cash_planning/warrant_list.html", {"items":tenant_model(CashWarrant, request.user, organization_field="organization").select_related("organization","cash_plan")})

@login_required
def warrant_create(request):
    """warrant create."""
    form = CashWarrantForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("WAR", item.fiscal_year)
        item.requested_by = request.user
        try:
            item.full_clean(); item.save()
            messages.success(request, "Cash warrant created.")
            return redirect("cash_planning:warrant_detail", pk=item.pk)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "cash_planning/simple_form.html", {"form":form,"title":"New Cash Warrant"})

@login_required
def warrant_detail(request, pk):
    """warrant detail."""
    return render(request, "cash_planning/warrant_detail.html", {"item":get_object_or_404(tenant_model(CashWarrant, request.user, organization_field="organization"), pk=pk)})

@login_required
def warrant_submit(request, pk):
    """warrant submit."""
    item = get_object_or_404(tenant_model(CashWarrant, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            submit_warrant(item, request.user); messages.success(request, "Warrant submitted.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("cash_planning:warrant_detail", pk=pk)

@login_required
def warrant_approve(request, pk):
    """warrant approve."""
    item = get_object_or_404(tenant_model(CashWarrant, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            approve_warrant(item, request.user); messages.success(request, "Warrant approved.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("cash_planning:warrant_detail", pk=pk)

@login_required
def release_create(request):
    """release create."""
    if request.method == "POST":
        form = MonthlyReleaseForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)
            item.reference = _seq("REL", item.warrant.fiscal_year)
            fs = ReleaseAllocationFormSet(request.POST, instance=item)
            if fs.is_valid():
                item.save(); fs.save()
                messages.success(request, "Monthly release created.")
                return redirect("cash_planning:warrant_detail", pk=item.warrant_id)
        else:
            fs = ReleaseAllocationFormSet(request.POST)
    else:
        form = MonthlyReleaseForm(); fs = ReleaseAllocationFormSet()
    return render(request, "cash_planning/release_form.html", {"form":form,"formset":fs})

@login_required
def release_execute(request, pk):
    """release execute."""
    item = get_object_or_404(tenant_model(MonthlyRelease, request.user, organization_field="warrant__organization"), pk=pk)
    if request.method == "POST":
        try:
            release_monthly_limit(item, request.user); messages.success(request, "Monthly release implemented.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("cash_planning:warrant_detail", pk=item.warrant_id)

@login_required
def tsa_list(request):
    """tsa list."""
    return render(request, "cash_planning/tsa_list.html", {"items":TSAAllocationDecision.objects.select_related("forecast")})

@login_required
def tsa_create(request):
    """tsa create."""
    form = TSAAllocationDecisionForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("TSA", item.forecast.fiscal_year)
        item.prepared_by = request.user
        try:
            item.full_clean(); item.save()
            messages.success(request, "TSA allocation decision created.")
            return redirect("cash_planning:tsa_list")
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "cash_planning/simple_form.html", {"form":form,"title":"TSA Cash Allocation Decision"})

@login_required
def tsa_approve(request, pk):
    """tsa approve."""
    item = get_object_or_404(TSAAllocationDecision, pk=pk)
    if request.method == "POST":
        try:
            approve_tsa_decision(item, request.user); messages.success(request, "TSA decision approved.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("cash_planning:tsa_list")
