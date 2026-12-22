"""Module: views.
"""
from core.tenancy import tenant_model, is_system_admin


def _can_manage_commitments(user):
    return bool(getattr(user, 'is_staff', False) or is_system_admin(user))
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from .forms import CommitmentForm, CommitmentLiquidationForm
from .models import Commitment, BudgetControlLog
from .services import next_reference, submit_commitment, approve_commitment, liquidate_commitment, base_available_budget

@login_required
def dashboard(request):
    """dashboard."""
    qs = tenant_model(Commitment, request.user, organization_field="organization").all()
    return render(request, "commitments/dashboard.html", {
        "total": qs.count(),
        "draft": qs.filter(status="draft").count(),
        "submitted": qs.filter(status="submitted").count(),
        "approved": qs.filter(status="approved").count(),
        "partially_liquidated": qs.filter(status="partially_liquidated").count(),
        "recent": qs.select_related("organization","budget_line")[:8],
    })

@login_required
def list_view(request):
    """list view."""
    items = tenant_model(Commitment, request.user, organization_field="organization").select_related("organization","fiscal_year","budget_line")
    return render(request, "commitments/list.html", {"items": items})

@login_required
def create_view(request):
    """create view."""
    form = CommitmentForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.created_by = request.user
        item.reference = next_reference("COM", item.fiscal_year)
        try:
            passed, available = __import__("commitments.services", fromlist=["check_budget"]).check_budget(
                budget_line=item.budget_line, amount=item.amount, organization=item.organization,
                user=request.user, transaction_type="commitment_draft", transaction_reference=item.reference
            )
            if not passed:
                form.add_error("amount", f"Budget control failed. Available budget is D{available:,.2f}.")
            else:
                item.full_clean()
                item.save()
                messages.success(request, f"Commitment {item.reference} created.")
                return redirect("commitments:detail", pk=item.pk)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "commitments/form.html", {"form":form})

@login_required
def detail_view(request, pk):
    """detail view."""
    item = get_object_or_404(tenant_model(Commitment, request.user, organization_field="organization").select_related("organization","fiscal_year","budget_line","created_by","approved_by"), pk=pk)
    return render(request, "commitments/detail.html", {
        "item":item,
        "liq_form":CommitmentLiquidationForm(),
        "available_budget":base_available_budget(item.budget_line),
    })

@login_required
def submit_view(request, pk):
    """submit view."""
    item = get_object_or_404(tenant_model(Commitment, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        if item.created_by_id != request.user.id and not _can_manage_commitments(request.user):
            messages.error(request, "Only the creator or an authorized manager can submit this commitment.")
            return redirect("commitments:detail", pk=pk)
        try:
            submit_commitment(item, request.user)
            messages.success(request, "Commitment submitted for approval.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("commitments:detail", pk=pk)

@login_required
def approve_view(request, pk):
    """approve view."""
    item = get_object_or_404(tenant_model(Commitment, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        if not _can_manage_commitments(request.user):
            messages.error(request, "You do not have permission to approve commitments.")
        elif item.created_by_id == request.user.id and not is_system_admin(request.user):
            messages.error(request, "Segregation of duties: the creator cannot approve this commitment.")
        else:
            try:
                approve_commitment(item, request.user)
                messages.success(request, "Commitment approved. Budget is now reserved.")
            except Exception as e:
                messages.error(request, str(e))
    return redirect("commitments:detail", pk=pk)

@login_required
def liquidate_view(request, pk):
    """liquidate view."""
    item = get_object_or_404(tenant_model(Commitment, request.user, organization_field="organization"), pk=pk)
    form = CommitmentLiquidationForm(request.POST)
    if request.method == "POST" and form.is_valid():
        if not _can_manage_commitments(request.user):
            messages.error(request, "You do not have permission to liquidate commitments.")
        else:
            try:
                liquidate_commitment(
                    item, form.cleaned_data["amount"], request.user,
                    form.cleaned_data["source_module"],
                    form.cleaned_data["source_reference"],
                    form.cleaned_data["remarks"],
                )
                messages.success(request, "Commitment liquidation recorded.")
            except Exception as e:
                messages.error(request, str(e))
    return redirect("commitments:detail", pk=pk)

@login_required
def control_log(request):
    """control log."""
    items = tenant_model(BudgetControlLog, request.user, organization_field="organization").select_related("organization","budget_line","checked_by")[:500]
    return render(request, "commitments/control_log.html", {"items": items})
