"""Module: views.
"""
from core.tenancy import tenant_model
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import redirect, render

from .services import global_search, role_landing

@login_required
def dashboard(request):
    """dashboard."""
    ctx = {}

    # Fiscal year
    try:
        from ledger.models import FiscalYear
        fy = FiscalYear.objects.order_by("-id").first()
        ctx["active_fiscal_year"] = fy.name if fy else "No active fiscal year"
    except Exception:
        ctx["active_fiscal_year"] = "Unavailable"

    # Budget
    try:
        from budget.models import BudgetLine
        agg = tenant_model(BudgetLine, request.user, organization_field="organization", allow_payment_centre_all=False).aggregate(v=Sum("approved_amount"))
        total_budget = agg["v"] or Decimal("0")
    except Exception:
        total_budget = Decimal("0")

    # Commitments
    try:
        from commitments.models import Commitment
        agg = tenant_model(Commitment, request.user, organization_field="organization", allow_payment_centre_all=False).exclude(status__in=["cancelled","rejected"]).aggregate(v=Sum("amount"))
        total_commitments = agg["v"] or Decimal("0")
    except Exception:
        total_commitments = Decimal("0")

    # Payments / vouchers
    try:
        from payables.models import PaymentVoucher
        agg = tenant_model(PaymentVoucher, request.user, organization_field="organization", allow_payment_centre_all=False).exclude(status__in=["rejected","cancelled"]).aggregate(v=Sum("net_amount"))
        total_payments = agg["v"] or Decimal("0")
        ctx["pending_vouchers"] = tenant_model(PaymentVoucher, request.user, organization_field="organization", allow_payment_centre_all=False).filter(status__in=["submitted","approved"]).count()
    except Exception:
        total_payments = Decimal("0")
        ctx["pending_vouchers"] = 0

    # Cash
    try:
        from treasury.models import GovernmentBankAccount
        agg = tenant_model(GovernmentBankAccount, request.user, organization_field="organization", allow_payment_centre_all=False).aggregate(v=Sum("current_balance"))
        cash_balance = agg["v"] or Decimal("0")
    except Exception:
        cash_balance = Decimal("0")

    ctx["total_budget"] = f"{total_budget:,.2f}"
    ctx["total_commitments"] = f"{total_commitments:,.2f}"
    ctx["total_payments"] = f"{total_payments:,.2f}"
    ctx["cash_balance"] = f"{cash_balance:,.2f}"

    if total_budget:
        ctx["commitment_percent"] = f"{(total_commitments / total_budget * 100):.2f}"
        ctx["payment_percent"] = f"{(total_payments / total_budget * 100):.2f}"
        ctx["budget_utilization"] = f"{((total_commitments + total_payments) / total_budget * 100):.0f}"
    else:
        ctx["commitment_percent"] = "0.00"
        ctx["payment_percent"] = "0.00"
        ctx["budget_utilization"] = "0"

    # Contracts expiring in next 30 days
    try:
        from contracts.models import Contract
        from django.utils import timezone
        from datetime import timedelta
        today = timezone.now().date()
        ctx["expiring_contracts"] = tenant_model(
            Contract, request.user, organization_field="organization", allow_payment_centre_all=False
        ).filter(
            status="active",
            end_date__gte=today,
            end_date__lte=today + timedelta(days=30)
        ).count()
    except Exception:
        ctx["expiring_contracts"] = 0

    # Recent official docs
    try:
        from official_docs.models import GeneratedDocument
        ctx["recent_documents"] = GeneratedDocument.objects.select_related("template").all()[:3]
    except Exception:
        ctx["recent_documents"] = []

    return render(request, "portal/dashboard.html", ctx)

@login_required
def home(request):
    """home."""
    return redirect(role_landing(request.user))

@login_required
def search(request):
    """search."""
    q = request.GET.get("q","")
    return render(request, "portal/search.html", {
        "query": q,
        "results": global_search(q),
    })
