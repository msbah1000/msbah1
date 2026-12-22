"""Module: views.
"""
from core.tenancy import tenant_model
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from .forms import (
    RevenueCategoryForm, RevenueSourceForm, PayerForm, RevenueAssessmentForm,
    RevenueCollectionForm, RevenueDepositForm, RevenueDepositItemFormSet, RevenueReconciliationForm
)
from .models import (
    RevenueCategory, RevenueSource, Payer, RevenueAssessment, RevenueCollection,
    RevenueDeposit, RevenueReconciliation
)
from .services import (
    _seq, issue_assessment, record_collection, recalc_deposit_total,
    confirm_deposit, post_collection_to_ledger
)

@login_required
def dashboard(request):
    """dashboard."""
    assessments = tenant_model(RevenueAssessment, request.user, organization_field="organization").all()
    collections = tenant_model(RevenueCollection, request.user, organization_field="assessment__organization").all()
    total_assessed = sum((x.amount_due for x in assessments), 0)
    total_collected = sum((x.amount for x in collections), 0)
    total_outstanding = sum((x.outstanding_amount for x in assessments), 0)
    return render(request, "revenue/dashboard.html", {
        "source_count": RevenueSource.objects.filter(active=True).count(),
        "payer_count": Payer.objects.count(),
        "assessment_count": assessments.count(),
        "collection_count": collections.count(),
        "total_assessed": total_assessed,
        "total_collected": total_collected,
        "total_outstanding": total_outstanding,
        "recent": collections.select_related("assessment__payer","assessment__revenue_source")[:8],
    })

@login_required
def category_list(request):
    """category list."""
    return render(request, "revenue/category_list.html", {"items":RevenueCategory.objects.all()})

@login_required
def category_create(request):
    """category create."""
    form = RevenueCategoryForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Revenue category created.")
        return redirect("revenue:category_list")
    return render(request, "revenue/simple_form.html", {"form":form,"title":"New Revenue Category"})

@login_required
def source_list(request):
    """source list."""
    return render(request, "revenue/source_list.html", {"items":RevenueSource.objects.select_related("category","organization")})

@login_required
def source_create(request):
    """source create."""
    form = RevenueSourceForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Revenue source created.")
        return redirect("revenue:source_list")
    return render(request, "revenue/simple_form.html", {"form":form,"title":"New Revenue Source"})

@login_required
def payer_list(request):
    """payer list."""
    return render(request, "revenue/payer_list.html", {"items":Payer.objects.all()})

@login_required
def payer_create(request):
    """payer create."""
    form = PayerForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Payer created.")
        return redirect("revenue:payer_list")
    return render(request, "revenue/simple_form.html", {"form":form,"title":"New Payer"})

@login_required
def assessment_list(request):
    """assessment list."""
    return render(request, "revenue/assessment_list.html", {"items":tenant_model(RevenueAssessment, request.user, organization_field="organization").select_related("payer","revenue_source","organization")})

@login_required
def assessment_create(request):
    """assessment create."""
    form = RevenueAssessmentForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("RAS", item.fiscal_year)
        item.created_by = request.user
        try:
            item.full_clean()
            item.save()
            messages.success(request, f"Assessment {item.reference} created.")
            return redirect("revenue:assessment_detail", pk=item.pk)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "revenue/simple_form.html", {"form":form,"title":"New Revenue Assessment"})

@login_required
def assessment_detail(request, pk):
    """assessment detail."""
    item = get_object_or_404(tenant_model(RevenueAssessment, request.user, organization_field="organization"), pk=pk)
    return render(request, "revenue/assessment_detail.html", {"item":item})

@login_required
def assessment_issue(request, pk):
    """assessment issue."""
    item = get_object_or_404(tenant_model(RevenueAssessment, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        issue_assessment(item, request.user)
        messages.success(request, "Assessment issued.")
    return redirect("revenue:assessment_detail", pk=pk)

@login_required
def collection_list(request):
    """collection list."""
    return render(request, "revenue/collection_list.html", {"items":tenant_model(RevenueCollection, request.user, organization_field="organization").select_related("assessment__payer","assessment__revenue_source")})

@login_required
def collection_create(request):
    """collection create."""
    form = RevenueCollectionForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("COL", item.assessment.fiscal_year)
        item.collected_by = request.user
        try:
            item.full_clean()
            receipt = record_collection(item, request.user)
            messages.success(request, f"Collection recorded. Receipt {receipt.receipt_number} issued.")
            return redirect("revenue:collection_detail", pk=item.pk)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "revenue/simple_form.html", {"form":form,"title":"Record Revenue Collection"})

@login_required
def collection_detail(request, pk):
    """collection detail."""
    item = get_object_or_404(tenant_model(RevenueCollection, request.user, organization_field="organization"), pk=pk)
    return render(request, "revenue/collection_detail.html", {"item":item})

@login_required
def collection_post(request, pk):
    """collection post."""
    item = get_object_or_404(tenant_model(RevenueCollection, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            journal = post_collection_to_ledger(item, request.user)
            messages.success(request, f"Posted to General Ledger as {journal.reference if journal else 'already posted'}.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("revenue:collection_detail", pk=pk)

@login_required
def deposit_list(request):
    """deposit list."""
    return render(request, "revenue/deposit_list.html", {"items":RevenueDeposit.objects.select_related("bank_account")})

@login_required
def deposit_create(request):
    """deposit create."""
    if request.method == "POST":
        form = RevenueDepositForm(request.POST)
        if form.is_valid():
            dep = form.save(commit=False)
            fy = None
            dep.reference = _seq("DEP", fy)
            dep.prepared_by = request.user
            formset = RevenueDepositItemFormSet(request.POST, instance=dep)
            if formset.is_valid():
                dep.save()
                formset.save()
                recalc_deposit_total(dep)
                messages.success(request, f"Deposit {dep.reference} created.")
                return redirect("revenue:deposit_detail", pk=dep.pk)
        else:
            formset = RevenueDepositItemFormSet(request.POST)
    else:
        form = RevenueDepositForm()
        formset = RevenueDepositItemFormSet()
    return render(request, "revenue/deposit_form.html", {"form":form,"formset":formset})

@login_required
def deposit_detail(request, pk):
    """deposit detail."""
    item = get_object_or_404(RevenueDeposit, pk=pk)
    return render(request, "revenue/deposit_detail.html", {"item":item})

@login_required
def deposit_confirm(request, pk):
    """deposit confirm."""
    item = get_object_or_404(RevenueDeposit, pk=pk)
    if request.method == "POST":
        try:
            confirm_deposit(item, request.user)
            messages.success(request, "Revenue deposit confirmed and Treasury balance updated.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("revenue:deposit_detail", pk=pk)

@login_required
def reconciliation_list(request):
    """reconciliation list."""
    return render(request, "revenue/reconciliation_list.html", {"items":RevenueReconciliation.objects.select_related("deposit","bank_statement")})

@login_required
def reconciliation_create(request):
    """reconciliation create."""
    form = RevenueReconciliationForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("RREC")
        item.prepared_by = request.user
        try:
            item.full_clean()
            item.save()
            messages.success(request, f"Revenue reconciliation {item.reference} created.")
            return redirect("revenue:reconciliation_list")
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "revenue/simple_form.html", {"form":form,"title":"New Revenue Reconciliation"})
