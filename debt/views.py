"""Module: views.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from .forms import (
    CreditorForm, LoanAgreementForm, DebtDisbursementForm,
    DebtServiceScheduleForm, DebtServicePaymentForm, GovernmentGuaranteeForm
)
from .models import (
    Creditor, LoanAgreement, DebtDisbursement,
    DebtServiceSchedule, DebtServicePayment, GovernmentGuarantee
)
from .services import _seq, receive_disbursement, process_debt_service_payment, post_debt_payment_to_ledger

@login_required
def dashboard(request):
    """dashboard."""
    loans = LoanAgreement.objects.all()
    guarantees = GovernmentGuarantee.objects.filter(status="active")
    return render(request, "debt/dashboard.html", {
        "loan_count": loans.count(),
        "active_loans": loans.filter(status__in=["active","fully_disbursed","repaying"]).count(),
        "creditor_count": Creditor.objects.filter(active=True).count(),
        "outstanding_principal": sum((x.outstanding_principal for x in loans), 0),
        "guarantee_total": sum((x.guaranteed_amount for x in guarantees), 0),
        "recent": loans.select_related("creditor","borrower")[:8],
    })

@login_required
def creditor_list(request):
    """creditor list."""
    return render(request, "debt/creditor_list.html", {"items":Creditor.objects.all()})

@login_required
def creditor_create(request):
    """creditor create."""
    form = CreditorForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Creditor created.")
        return redirect("debt:creditor_list")
    return render(request, "debt/simple_form.html", {"form":form,"title":"New Creditor"})

@login_required
def loan_list(request):
    """loan list."""
    return render(request, "debt/loan_list.html", {"items":LoanAgreement.objects.select_related("creditor","borrower","project")})

@login_required
def loan_create(request):
    """loan create."""
    form = LoanAgreementForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("LOAN")
        item.created_by = request.user
        try:
            item.full_clean()
            item.save()
            messages.success(request, f"Loan {item.reference} created.")
            return redirect("debt:loan_detail", pk=item.pk)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "debt/simple_form.html", {"form":form,"title":"New Loan Agreement"})

@login_required
def loan_detail(request, pk):
    """loan detail."""
    item = get_object_or_404(LoanAgreement, pk=pk)
    return render(request, "debt/loan_detail.html", {"item":item})

@login_required
def disbursement_create(request):
    """disbursement create."""
    form = DebtDisbursementForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("DDB")
        item.recorded_by = request.user
        item.local_currency_amount = item.amount * item.exchange_rate
        try:
            item.full_clean()
            item.save()
            messages.success(request, f"Debt disbursement {item.reference} recorded.")
            return redirect("debt:loan_detail", pk=item.loan_id)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "debt/simple_form.html", {"form":form,"title":"Debt Disbursement"})

@login_required
def disbursement_receive(request, pk):
    """disbursement receive."""
    item = get_object_or_404(DebtDisbursement, pk=pk)
    if request.method == "POST":
        try:
            receive_disbursement(item, request.user)
            messages.success(request, "Debt disbursement received and Treasury balance updated.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("debt:loan_detail", pk=item.loan_id)

@login_required
def schedule_create(request):
    """schedule create."""
    form = DebtServiceScheduleForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        try:
            item.full_clean()
            item.save()
            messages.success(request, "Debt service schedule line created.")
            return redirect("debt:loan_detail", pk=item.loan_id)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "debt/simple_form.html", {"form":form,"title":"Debt Service Schedule"})

@login_required
def payment_create(request):
    """payment create."""
    form = DebtServicePaymentForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("DSP")
        item.processed_by = request.user
        try:
            process_debt_service_payment(item, request.user)
            messages.success(request, f"Debt payment {item.reference} processed.")
            return redirect("debt:loan_detail", pk=item.loan_id)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "debt/simple_form.html", {"form":form,"title":"Debt Service Payment"})

@login_required
def payment_post(request, pk):
    """payment post."""
    item = get_object_or_404(DebtServicePayment, pk=pk)
    if request.method == "POST":
        try:
            journal = post_debt_payment_to_ledger(item, request.user)
            messages.success(request, f"Debt service posted as {journal.reference if journal else 'already posted'}.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("debt:loan_detail", pk=item.loan_id)

@login_required
def guarantee_list(request):
    """guarantee list."""
    return render(request, "debt/guarantee_list.html", {"items":GovernmentGuarantee.objects.select_related("guaranteed_entity","creditor")})

@login_required
def guarantee_create(request):
    """guarantee create."""
    form = GovernmentGuaranteeForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("GUA")
        item.created_by = request.user
        try:
            item.full_clean()
            item.save()
            messages.success(request, f"Government guarantee {item.reference} created.")
            return redirect("debt:guarantee_list")
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "debt/simple_form.html", {"form":form,"title":"New Government Guarantee"})
