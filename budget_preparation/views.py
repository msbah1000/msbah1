"""Module: views.
"""
from core.tenancy import tenant_model
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from .forms import *
from .models import *
from .services import _seq, recalc_submission, submit_budget, recommend_negotiation, approve_virement, publish_estimate_book

@login_required
def dashboard(request):
    """dashboard."""
    cycles = BudgetCycle.objects.all()
    return render(request, "budget_preparation/dashboard.html", {
        "cycles": cycles.count(),
        "active_cycle": cycles.exclude(status__in=["closed","appropriated"]).first(),
        "submissions": tenant_model(BudgetSubmission, request.user, organization_field="organization").count(),
        "submitted": tenant_model(BudgetSubmission, request.user, organization_field="organization").filter(status="submitted").count(),
        "supplementary": tenant_model(SupplementaryBudget, request.user, organization_field="organization").exclude(status="rejected").count(),
        "virements": tenant_model(BudgetVirement, request.user, organization_field="organization").exclude(status="rejected").count(),
        "recent": tenant_model(BudgetSubmission, request.user, organization_field="organization").select_related("organization","cycle")[:8],
    })

@login_required
def cycle_list(request):
    """cycle list."""
    return render(request, "budget_preparation/cycle_list.html", {"items":BudgetCycle.objects.select_related("fiscal_year")})

@login_required
def cycle_create(request):
    """cycle create."""
    form = BudgetCycleForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.created_by = request.user
        item.save()
        messages.success(request, "Budget cycle created.")
        return redirect("budget_preparation:cycle_list")
    return render(request, "budget_preparation/simple_form.html", {"form":form,"title":"New Budget Cycle"})

@login_required
def circular_create(request):
    """circular create."""
    form = BudgetCallCircularForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("BCC", item.cycle.fiscal_year)
        item.issued_by = request.user
        item.save()
        item.cycle.status = "call_issued"
        item.cycle.save(update_fields=["status"])
        messages.success(request, f"Budget Call Circular {item.reference} issued.")
        return redirect("budget_preparation:cycle_list")
    return render(request, "budget_preparation/simple_form.html", {"form":form,"title":"Issue Budget Call Circular"})

@login_required
def ceiling_list(request):
    """ceiling list."""
    return render(request, "budget_preparation/ceiling_list.html", {"items":tenant_model(MTEFCeiling, request.user, organization_field="organization").select_related("cycle","organization")})

@login_required
def ceiling_create(request):
    """ceiling create."""
    form = MTEFCeilingForm(request.POST or None)
    if form.is_valid():
        try:
            item = form.save(commit=False)
            item.full_clean()
            item.save()
            messages.success(request, "MTEF ceiling saved.")
            return redirect("budget_preparation:ceiling_list")
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "budget_preparation/simple_form.html", {"form":form,"title":"New MTEF Ceiling"})

@login_required
def submission_list(request):
    """submission list."""
    return render(request, "budget_preparation/submission_list.html", {"items":tenant_model(BudgetSubmission, request.user, organization_field="organization").select_related("cycle","organization")})

@login_required
def submission_create(request):
    """submission create."""
    if request.method == "POST":
        form = BudgetSubmissionForm(request.POST)
        if form.is_valid():
            sub = form.save(commit=False)
            sub.reference = _seq("BUDSUB", sub.cycle.fiscal_year)
            sub.submitted_by = request.user
            fs = BudgetSubmissionLineFormSet(request.POST, instance=sub)
            if fs.is_valid():
                sub.save()
                fs.save()
                recalc_submission(sub)
                messages.success(request, f"Budget submission {sub.reference} created.")
                return redirect("budget_preparation:submission_detail", pk=sub.pk)
        else:
            fs = BudgetSubmissionLineFormSet(request.POST)
    else:
        form = BudgetSubmissionForm()
        fs = BudgetSubmissionLineFormSet()
    return render(request, "budget_preparation/submission_form.html", {"form":form,"formset":fs})

@login_required
def submission_detail(request, pk):
    """submission detail."""
    return render(request, "budget_preparation/submission_detail.html", {"item":get_object_or_404(tenant_model(BudgetSubmission, request.user, organization_field="organization"), pk=pk)})

@login_required
def submission_submit(request, pk):
    """submission submit."""
    item = get_object_or_404(tenant_model(BudgetSubmission, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            submit_budget(item, request.user)
            messages.success(request, "Budget submission submitted.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("budget_preparation:submission_detail", pk=pk)

@login_required
def negotiation_create(request):
    """negotiation create."""
    form = BudgetNegotiationForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("NEG", item.submission.cycle.fiscal_year)
        item.recorded_by = request.user
        try:
            item.full_clean()
            item.save()
            recommend_negotiation(item, request.user)
            messages.success(request, "Budget negotiation recorded.")
            return redirect("budget_preparation:submission_detail", pk=item.submission_id)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "budget_preparation/simple_form.html", {"form":form,"title":"Budget Negotiation"})

@login_required
def cabinet_list(request):
    """cabinet list."""
    return render(request, "budget_preparation/cabinet_list.html", {"items":tenant_model(CabinetCeiling, request.user, organization_field="organization").select_related("cycle","organization")})

@login_required
def cabinet_create(request):
    """cabinet create."""
    form = CabinetCeilingForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.approved_by = request.user
        try:
            item.full_clean(); item.save()
            messages.success(request, "Cabinet ceiling saved.")
            return redirect("budget_preparation:cabinet_list")
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "budget_preparation/simple_form.html", {"form":form,"title":"Cabinet Approved Ceiling"})

@login_required
def appropriation_list(request):
    """appropriation list."""
    return render(request, "budget_preparation/appropriation_list.html", {"items":AppropriationAct.objects.select_related("cycle")})

@login_required
def appropriation_create(request):
    """appropriation create."""
    if request.method == "POST":
        form = AppropriationActForm(request.POST)
        if form.is_valid():
            act = form.save(commit=False)
            act.reference = _seq("APP", act.cycle.fiscal_year)
            act.created_by = request.user
            fs = AppropriationLineFormSet(request.POST, instance=act)
            if fs.is_valid():
                act.save(); fs.save()
                act.total_appropriation = sum((x.total_amount for x in act.lines.all()), 0)
                act.save(update_fields=["total_appropriation"])
                messages.success(request, "Appropriation Act record created.")
                return redirect("budget_preparation:appropriation_list")
        else:
            fs = AppropriationLineFormSet(request.POST)
    else:
        form = AppropriationActForm(); fs = AppropriationLineFormSet()
    return render(request, "budget_preparation/appropriation_form.html", {"form":form,"formset":fs})

@login_required
def supplementary_list(request):
    """supplementary list."""
    return render(request, "budget_preparation/supplementary_list.html", {"items":tenant_model(SupplementaryBudget, request.user, organization_field="organization").select_related("cycle","organization")})

@login_required
def supplementary_create(request):
    """supplementary create."""
    form = SupplementaryBudgetForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("SUP", item.cycle.fiscal_year)
        item.requested_by = request.user
        item.save()
        messages.success(request, "Supplementary budget request created.")
        return redirect("budget_preparation:supplementary_list")
    return render(request, "budget_preparation/simple_form.html", {"form":form,"title":"Supplementary Budget Request"})

@login_required
def virement_list(request):
    """virement list."""
    return render(request, "budget_preparation/virement_list.html", {"items":tenant_model(BudgetVirement, request.user, organization_field="organization").select_related("organization","from_budget_line","to_budget_line")})

@login_required
def virement_create(request):
    """virement create."""
    form = BudgetVirementForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("VIR", item.cycle.fiscal_year)
        item.requested_by = request.user
        try:
            item.full_clean(); item.save()
            messages.success(request, "Virement request created.")
            return redirect("budget_preparation:virement_list")
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "budget_preparation/simple_form.html", {"form":form,"title":"Budget Virement"})

@login_required
def virement_approve(request, pk):
    """virement approve."""
    item = get_object_or_404(tenant_model(BudgetVirement, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        try:
            approve_virement(item, request.user)
            messages.success(request, "Virement approved and budget lines updated.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("budget_preparation:virement_list")

@login_required
def estimate_book_create(request):
    """estimate book create."""
    form = ApprovedEstimateBookForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("EST", item.cycle.fiscal_year)
        item.published_by = request.user
        item.save()
        publish_estimate_book(item)
        messages.success(request, "Approved Estimate Book created.")
        return redirect("budget_preparation:dashboard")
    return render(request, "budget_preparation/simple_form.html", {"form":form,"title":"Approved Estimate Book"})
