"""Module: views.
"""
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404,redirect,render
from django.utils import timezone

from core.tenancy import tenant_model,is_agd_user
from .forms import (
    GovernmentBankAccountForm,PaymentBatchForm,PaymentBatchItemFormSet,
    BankStatementForm,BankStatementLineFormSet,BankReconciliationForm,
    TreasuryCashForecastForm,TreasuryCashForecastLineFormSet,
    PaymentScheduleForm,TreasuryTransferForm,BankStatementImportForm,
)
from .models import (
    GovernmentBankAccount,PaymentBatch,PaymentBatchItem,BankStatement,
    BankReconciliation,TreasuryCashForecast,PaymentSchedule,TreasuryTransfer,
    BankStatementImport,ReconciliationException,DailyTreasuryPosition,
)
from .services import (
    _seq,recalc_batch_total,submit_batch,approve_batch,release_batch,
    complete_payment_item,auto_match_statement,build_reconciliation,
    review_reconciliation,approve_reconciliation,schedule_authorized_voucher,
    approve_schedule,submit_transfer,approve_transfer,execute_transfer,
    calculate_daily_treasury_position,process_csv_statement_import,require_agd,
)

def _require_agd_view(request):
    """require agd view."""
    try:
        require_agd(request.user)
        return None
    except Exception as exc:
        messages.error(request,str(exc))
        return redirect("portal:dashboard")

@login_required
def dashboard(request):
    """dashboard."""
    if is_agd_user(request.user):
        accounts=GovernmentBankAccount.objects.filter(status="active")
    else:
        accounts=tenant_model(
            GovernmentBankAccount,request.user,organization_field="organization"
        ).filter(status="active")
    total_cash=accounts.aggregate(v=Sum("current_balance"))["v"] or Decimal("0")
    today=timezone.localdate()
    position=calculate_daily_treasury_position(today) if is_agd_user(request.user) else None
    return render(request,"treasury/dashboard.html",{
        "account_count":accounts.count(),
        "total_cash":total_cash,
        "pending_batches":PaymentBatch.objects.filter(status="submitted").count() if is_agd_user(request.user) else 0,
        "approved_batches":PaymentBatch.objects.filter(status="approved").count() if is_agd_user(request.user) else 0,
        "statements":BankStatement.objects.count() if is_agd_user(request.user) else 0,
        "unreconciled":BankStatement.objects.exclude(status="reconciled").count() if is_agd_user(request.user) else 0,
        "recent_batches":PaymentBatch.objects.select_related("bank_account")[:8] if is_agd_user(request.user) else [],
        "position":position,
    })

@login_required
def account_list(request):
    """account list."""
    if is_agd_user(request.user):
        items=GovernmentBankAccount.objects.select_related("organization","parent_tsa_account","gl_account")
    else:
        items=tenant_model(
            GovernmentBankAccount,request.user,organization_field="organization"
        ).select_related("organization","parent_tsa_account","gl_account")
    return render(request,"treasury/account_list.html",{"items":items})

@login_required
def account_create(request):
    """account create."""
    # Creates a new record/document in controlled initial state.
    guard=_require_agd_view(request)
    if guard:return guard
    form=GovernmentBankAccountForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False)
        if item.current_balance==0:
            item.current_balance=item.opening_balance
        try:
            item.full_clean();item.save()
            messages.success(request,"Government bank account created.")
            return redirect("treasury:account_list")
        except Exception as e:
            form.add_error(None,str(e))
    return render(request,"treasury/simple_form.html",{"form":form,"title":"New Government Bank Account"})

@login_required
def batch_list(request):
    """batch list."""
    guard=_require_agd_view(request)
    if guard:return guard
    return render(request,"treasury/batch_list.html",{"items":PaymentBatch.objects.select_related("bank_account")})

@login_required
def batch_create(request):
    """batch create."""
    # Creates a new record/document in controlled initial state.
    guard=_require_agd_view(request)
    if guard:return guard
    if request.method=="POST":
        form=PaymentBatchForm(request.POST)
        if form.is_valid():
            batch=form.save(commit=False)
            batch.reference=_seq("TB")
            batch.prepared_by=request.user
            formset=PaymentBatchItemFormSet(request.POST,instance=batch)
            if formset.is_valid():
                batch.save();formset.save();recalc_batch_total(batch)
                messages.success(request,f"Payment batch {batch.reference} created.")
                return redirect("treasury:batch_detail",pk=batch.pk)
        else:
            formset=PaymentBatchItemFormSet(request.POST)
    else:
        form=PaymentBatchForm()
        formset=PaymentBatchItemFormSet()
    return render(request,"treasury/batch_form.html",{"form":form,"formset":formset})

@login_required
def batch_detail(request,pk):
    """batch detail."""
    guard=_require_agd_view(request)
    if guard:return guard
    item=get_object_or_404(PaymentBatch.objects.select_related(
        "bank_account","prepared_by","approved_by","released_by"
    ),pk=pk)
    return render(request,"treasury/batch_detail.html",{"item":item})

@login_required
def batch_submit(request,pk):
    """batch submit."""
    # Submission moves record into approval workflow after validation checks.
    guard=_require_agd_view(request)
    if guard:return guard
    item=get_object_or_404(PaymentBatch,pk=pk)
    if request.method=="POST":
        try:submit_batch(item,request.user);messages.success(request,"Treasury batch submitted.")
        except Exception as e:messages.error(request,str(e))
    return redirect("treasury:batch_detail",pk=pk)

@login_required
def batch_approve(request,pk):
    """batch approve."""
    # Approval step enforces status/permission/segregation rules before state change.
    guard=_require_agd_view(request)
    if guard:return guard
    item=get_object_or_404(PaymentBatch,pk=pk)
    if request.method=="POST":
        try:approve_batch(item,request.user);messages.success(request,"Treasury batch approved.")
        except Exception as e:messages.error(request,str(e))
    return redirect("treasury:batch_detail",pk=pk)

@login_required
def batch_release(request,pk):
    """batch release."""
    # Release executes the financial action (e.g. cash/budget effect) after checks.
    guard=_require_agd_view(request)
    if guard:return guard
    item=get_object_or_404(PaymentBatch,pk=pk)
    if request.method=="POST":
        try:release_batch(item,request.user);messages.success(request,"Treasury batch released to bank.")
        except Exception as e:messages.error(request,str(e))
    return redirect("treasury:batch_detail",pk=pk)

@login_required
def payment_complete(request,pk):
    """payment complete."""
    guard=_require_agd_view(request)
    if guard:return guard
    item=get_object_or_404(PaymentBatchItem,pk=pk)
    if request.method=="POST":
        ref=request.POST.get("bank_reference","").strip()
        try:
            complete_payment_item(item,request.user,ref)
            messages.success(request,"Bank payment confirmed and voucher settled.")
        except Exception as e:messages.error(request,str(e))
    return redirect("treasury:batch_detail",pk=item.batch_id)

@login_required
def schedule_list(request):
    """schedule list."""
    guard=_require_agd_view(request)
    if guard:return guard
    return render(request,"treasury/schedule_list.html",{
        "items":PaymentSchedule.objects.select_related("voucher","voucher__organization","approved_by")
    })

@login_required
def schedule_create(request):
    """schedule create."""
    # Creates a new record/document in controlled initial state.
    guard=_require_agd_view(request)
    if guard:return guard
    form=PaymentScheduleForm(request.POST or None)
    if form.is_valid():
        try:
            item=schedule_authorized_voucher(
                form.cleaned_data["voucher"],request.user,
                form.cleaned_data["scheduled_date"],form.cleaned_data["priority"],
                form.cleaned_data.get("reason","")
            )
            messages.success(request,f"Payment {item.reference} scheduled.")
            return redirect("treasury:schedule_list")
        except Exception as e:form.add_error(None,str(e))
    return render(request,"treasury/simple_form.html",{"form":form,"title":"Schedule Government Payment"})

@login_required
def schedule_approve(request,pk):
    """schedule approve."""
    # Approval step enforces status/permission/segregation rules before state change.
    guard=_require_agd_view(request)
    if guard:return guard
    item=get_object_or_404(PaymentSchedule,pk=pk)
    if request.method=="POST":
        try:approve_schedule(item,request.user);messages.success(request,"Payment schedule approved.")
        except Exception as e:messages.error(request,str(e))
    return redirect("treasury:schedule_list")

@login_required
def transfer_list(request):
    """transfer list."""
    guard=_require_agd_view(request)
    if guard:return guard
    return render(request,"treasury/transfer_list.html",{
        "items":TreasuryTransfer.objects.select_related("from_account","to_account","journal")
    })

@login_required
def transfer_create(request):
    """transfer create."""
    # Creates a new record/document in controlled initial state.
    guard=_require_agd_view(request)
    if guard:return guard
    form=TreasuryTransferForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False)
        item.reference=_seq("TT")
        item.prepared_by=request.user
        try:
            item.full_clean();item.save()
            messages.success(request,f"Treasury transfer {item.reference} created.")
            return redirect("treasury:transfer_list")
        except Exception as e:form.add_error(None,str(e))
    return render(request,"treasury/simple_form.html",{"form":form,"title":"Treasury Bank Transfer"})

@login_required
def transfer_submit(request,pk):
    """transfer submit."""
    # Submission moves record into approval workflow after validation checks.
    guard=_require_agd_view(request)
    if guard:return guard
    item=get_object_or_404(TreasuryTransfer,pk=pk)
    if request.method=="POST":
        try:submit_transfer(item,request.user);messages.success(request,"Transfer submitted.")
        except Exception as e:messages.error(request,str(e))
    return redirect("treasury:transfer_list")

@login_required
def transfer_approve(request,pk):
    """transfer approve."""
    # Approval step enforces status/permission/segregation rules before state change.
    guard=_require_agd_view(request)
    if guard:return guard
    item=get_object_or_404(TreasuryTransfer,pk=pk)
    if request.method=="POST":
        try:approve_transfer(item,request.user);messages.success(request,"Transfer approved.")
        except Exception as e:messages.error(request,str(e))
    return redirect("treasury:transfer_list")

@login_required
def transfer_execute(request,pk):
    """transfer execute."""
    guard=_require_agd_view(request)
    if guard:return guard
    item=get_object_or_404(TreasuryTransfer,pk=pk)
    if request.method=="POST":
        try:execute_transfer(item,request.user);messages.success(request,"Treasury transfer executed and posted to GL.")
        except Exception as e:messages.error(request,str(e))
    return redirect("treasury:transfer_list")

@login_required
def forecast_list(request):
    """forecast list."""
    guard=_require_agd_view(request)
    if guard:return guard
    return render(request,"treasury/forecast_list.html",{"items":TreasuryCashForecast.objects.select_related("organization","fiscal_year")})

@login_required
def forecast_create(request):
    """forecast create."""
    # Creates a new record/document in controlled initial state.
    guard=_require_agd_view(request)
    if guard:return guard
    if request.method=="POST":
        form=TreasuryCashForecastForm(request.POST)
        if form.is_valid():
            item=form.save(commit=False);item.reference=_seq("TCF",item.fiscal_year);item.prepared_by=request.user
            formset=TreasuryCashForecastLineFormSet(request.POST,instance=item)
            if formset.is_valid():
                item.save();formset.save()
                # Recalculate summary from line data.
                inflows=item.lines.filter(line_type="inflow").aggregate(v=Sum("amount"))["v"] or Decimal("0")
                outflows=item.lines.filter(line_type="outflow").aggregate(v=Sum("amount"))["v"] or Decimal("0")
                item.expected_inflows=inflows;item.expected_outflows=outflows
                item.save(update_fields=["expected_inflows","expected_outflows"])
                messages.success(request,f"Cash forecast {item.reference} created.")
                return redirect("treasury:forecast_list")
        else:formset=TreasuryCashForecastLineFormSet(request.POST)
    else:
        form=TreasuryCashForecastForm();formset=TreasuryCashForecastLineFormSet()
    return render(request,"treasury/forecast_form.html",{"form":form,"formset":formset})

@login_required
def statement_list(request):
    """statement list."""
    guard=_require_agd_view(request)
    if guard:return guard
    return render(request,"treasury/statement_list.html",{"items":BankStatement.objects.select_related("bank_account")})

@login_required
def statement_create(request):
    """statement create."""
    # Creates a new record/document in controlled initial state.
    guard=_require_agd_view(request)
    if guard:return guard
    if request.method=="POST":
        form=BankStatementForm(request.POST)
        if form.is_valid():
            st=form.save(commit=False);st.reference=_seq("BST");st.imported_by=request.user
            formset=BankStatementLineFormSet(request.POST,instance=st)
            if formset.is_valid():
                st.save();formset.save();st.status="imported";st.save(update_fields=["status"])
                messages.success(request,f"Bank statement {st.reference} imported.")
                return redirect("treasury:statement_detail",pk=st.pk)
        else:formset=BankStatementLineFormSet(request.POST)
    else:
        form=BankStatementForm();formset=BankStatementLineFormSet()
    return render(request,"treasury/statement_form.html",{"form":form,"formset":formset})

@login_required
def statement_import(request):
    """statement import."""
    # Import maps external/source rows into internal models with normalization.
    guard=_require_agd_view(request)
    if guard:return guard
    form=BankStatementImportForm(request.POST or None,request.FILES or None)
    if form.is_valid():
        item=form.save(commit=False);item.reference=_seq("BSI");item.imported_by=request.user
        item.save()
        try:
            st=process_csv_statement_import(item,request.user)
            messages.success(request,f"Bank file processed as statement {st.reference}.")
            return redirect("treasury:statement_detail",pk=st.pk)
        except Exception as e:
            item.status="failed";item.error_message=str(e);item.save(update_fields=["status","error_message"])
            form.add_error(None,str(e))
    return render(request,"treasury/simple_form.html",{"form":form,"title":"Import Bank Statement CSV"})

@login_required
def statement_detail(request,pk):
    """statement detail."""
    guard=_require_agd_view(request)
    if guard:return guard
    item=get_object_or_404(BankStatement,pk=pk)
    return render(request,"treasury/statement_detail.html",{"item":item})

@login_required
def statement_match(request,pk):
    """statement match."""
    # Matching links related records using keys/tolerance rules.
    guard=_require_agd_view(request)
    if guard:return guard
    item=get_object_or_404(BankStatement,pk=pk)
    if request.method=="POST":
        count=auto_match_statement(item)
        messages.success(request,f"{count} bank transaction(s) matched.")
    return redirect("treasury:statement_detail",pk=pk)

@login_required
def reconciliation_list(request):
    """reconciliation list."""
    guard=_require_agd_view(request)
    if guard:return guard
    return render(request,"treasury/reconciliation_list.html",{
        "items":BankReconciliation.objects.select_related("bank_account","statement")
    })

@login_required
def reconciliation_build(request,statement_id):
    """reconciliation build."""
    guard=_require_agd_view(request)
    if guard:return guard
    st=get_object_or_404(BankStatement,pk=statement_id)
    try:
        rec=build_reconciliation(st,request.user)
        messages.success(request,f"Reconciliation {rec.reference} prepared.")
    except Exception as e:messages.error(request,str(e))
    return redirect("treasury:reconciliation_list")

@login_required
def reconciliation_review(request,pk):
    """reconciliation review."""
    guard=_require_agd_view(request)
    if guard:return guard
    rec=get_object_or_404(BankReconciliation,pk=pk)
    if request.method=="POST":
        try:review_reconciliation(rec,request.user);messages.success(request,"Reconciliation reviewed.")
        except Exception as e:messages.error(request,str(e))
    return redirect("treasury:reconciliation_list")

@login_required
def reconciliation_approve(request,pk):
    """reconciliation approve."""
    # Approval step enforces status/permission/segregation rules before state change.
    guard=_require_agd_view(request)
    if guard:return guard
    rec=get_object_or_404(BankReconciliation,pk=pk)
    if request.method=="POST":
        try:approve_reconciliation(rec,request.user);messages.success(request,"Bank reconciliation approved.")
        except Exception as e:messages.error(request,str(e))
    return redirect("treasury:reconciliation_list")

@login_required
def exception_list(request):
    """exception list."""
    guard=_require_agd_view(request)
    if guard:return guard
    return render(request,"treasury/exception_list.html",{
        "items":ReconciliationException.objects.select_related("bank_account","statement_line","assigned_to")
    })
