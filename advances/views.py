"""Module: views.
"""
from core.tenancy import tenant_model
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from .forms import AdvanceTypeForm, StaffAdvanceForm, AdvanceRetirementForm, PettyCashFundForm, PettyCashTransactionForm, StaffClaimForm
from .models import AdvanceType, StaffAdvance, AdvanceRetirement, PettyCashFund, PettyCashTransaction, StaffClaim
from .services import (
    _seq, submit_advance, approve_advance, mark_advance_paid,
    submit_retirement, approve_retirement, process_petty_cash_transaction,
    post_petty_cash_expense_to_ledger, flag_overdue_advances
)

@login_required
def dashboard(request):
    """dashboard."""
    flag_overdue_advances()
    advances = tenant_model(StaffAdvance, request.user, organization_field="organization").all()
    return render(request, "advances/dashboard.html", {
        "advance_count": advances.count(),
        "outstanding": sum((x.outstanding_balance for x in advances), 0),
        "overdue": advances.filter(status="overdue").count(),
        "petty_funds": tenant_model(PettyCashFund, request.user, organization_field="organization").filter(active=True).count(),
        "claims": tenant_model(StaffClaim, request.user, organization_field="organization").count(),
        "recent": advances.select_related("organization","advance_type")[:8],
    })

@login_required
def type_list(request):
    """type list."""
    return render(request, "advances/type_list.html", {"items":AdvanceType.objects.all()})

@login_required
def type_create(request):
    """type create."""
    form = AdvanceTypeForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("advances:type_list")
    return render(request, "advances/simple_form.html", {"form":form,"title":"New Advance Type"})

@login_required
def advance_list(request):
    """advance list."""
    flag_overdue_advances()
    return render(request, "advances/advance_list.html", {"items":tenant_model(StaffAdvance, request.user, organization_field="organization").select_related("organization","advance_type","commitment")})

@login_required
def advance_create(request):
    """advance create."""
    form = StaffAdvanceForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("ADV", item.fiscal_year)
        item.requested_by = request.user
        try:
            item.full_clean()
            item.save()
            messages.success(request, f"Advance {item.reference} created.")
            return redirect("advances:advance_detail", pk=item.pk)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "advances/simple_form.html", {"form":form,"title":"New Staff Advance"})

@login_required
def advance_detail(request, pk):
    """advance detail."""
    return render(request, "advances/advance_detail.html", {"item":get_object_or_404(tenant_model(StaffAdvance, request.user, organization_field="organization"), pk=pk)})

@login_required
def advance_submit(request, pk):
    """advance submit."""
    item = get_object_or_404(tenant_model(StaffAdvance, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            submit_advance(item, request.user)
            messages.success(request, "Advance submitted.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("advances:advance_detail", pk=pk)

@login_required
def advance_approve(request, pk):
    """advance approve."""
    item = get_object_or_404(tenant_model(StaffAdvance, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            approve_advance(item, request.user)
            messages.success(request, "Advance approved and commitment reserved.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("advances:advance_detail", pk=pk)

@login_required
def advance_pay(request, pk):
    """advance pay."""
    item = get_object_or_404(tenant_model(StaffAdvance, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            mark_advance_paid(item, request.user)
            messages.success(request, "Advance marked paid.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("advances:advance_detail", pk=pk)

@login_required
def retirement_create(request):
    """retirement create."""
    form = AdvanceRetirementForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("RET")
        item.prepared_by = request.user
        try:
            item.full_clean()
            item.save()
            messages.success(request, f"Retirement {item.reference} created.")
            return redirect("advances:advance_detail", pk=item.advance_id)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "advances/simple_form.html", {"form":form,"title":"Advance Retirement"})

@login_required
def retirement_submit(request, pk):
    """retirement submit."""
    item = get_object_or_404(AdvanceRetirement, pk=pk)
    if request.method == "POST":
        submit_retirement(item, request.user)
        messages.success(request, "Retirement submitted.")
    return redirect("advances:advance_detail", pk=item.advance_id)

@login_required
def retirement_approve(request, pk):
    """retirement approve."""
    item = get_object_or_404(AdvanceRetirement, pk=pk)
    if request.method == "POST":
        try:
            approve_retirement(item, request.user)
            messages.success(request, "Retirement approved.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("advances:advance_detail", pk=item.advance_id)

@login_required
def petty_fund_list(request):
    """petty fund list."""
    return render(request, "advances/petty_fund_list.html", {"items":tenant_model(PettyCashFund, request.user, organization_field="organization").select_related("organization")})

@login_required
def petty_fund_create(request):
    """petty fund create."""
    form = PettyCashFundForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        if item.current_balance == 0:
            item.current_balance = item.authorized_float
        item.save()
        return redirect("advances:petty_fund_list")
    return render(request, "advances/simple_form.html", {"form":form,"title":"New Petty Cash Fund"})

@login_required
def petty_txn_list(request):
    """petty txn list."""
    return render(request, "advances/petty_txn_list.html", {"items":PettyCashTransaction.objects.select_related("fund")[:500]})

@login_required
def petty_txn_create(request):
    """petty txn create."""
    form = PettyCashTransactionForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("PCT")
        item.processed_by = request.user
        try:
            item.full_clean()
            process_petty_cash_transaction(item)
            messages.success(request, f"Petty cash transaction {item.reference} posted.")
            return redirect("advances:petty_txn_list")
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "advances/simple_form.html", {"form":form,"title":"Petty Cash Transaction"})

@login_required
def claim_list(request):
    """claim list."""
    return render(request, "advances/claim_list.html", {"items":tenant_model(StaffClaim, request.user, organization_field="organization").select_related("organization","budget_line")})

@login_required
def claim_create(request):
    """claim create."""
    form = StaffClaimForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("CLM")
        item.submitted_by = request.user
        item.save()
        messages.success(request, f"Staff claim {item.reference} created.")
        return redirect("advances:claim_list")
    return render(request, "advances/simple_form.html", {"form":form,"title":"New Staff Claim"})
