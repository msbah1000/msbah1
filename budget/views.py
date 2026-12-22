"""Module: views.
"""
from core.tenancy import tenant_model, is_system_admin

def _can_manage_budget(user):
    return bool(getattr(user, 'is_staff', False) or is_system_admin(user))
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import (
    ProgrammeForm, BudgetVersionForm, BudgetCeilingForm, BudgetLineForm,
    BudgetSubmissionForm, AppropriationForm, BudgetReleaseForm,
    VirementRequestForm, SupplementaryBudgetForm
)
from .models import (
    Programme, BudgetVersion, BudgetCeiling, BudgetLine, BudgetSubmission,
    Appropriation, BudgetRelease, VirementRequest, SupplementaryBudget,
    SubBudget, SubSubBudgetEntity, WarrantRelease, BudgetActual
)
from .services import create_audit, submit_for_approval, approve_virement, approve_supplementary

@login_required
def dashboard(request):
    """dashboard."""
    approved = tenant_model(BudgetLine, request.user, organization_field="organization").aggregate(v=Sum("approved_amount"))["v"] or Decimal("0.00")
    revised = sum((x.revised_budget for x in tenant_model(BudgetLine, request.user, organization_field="organization").all()), Decimal("0.00"))
    committed = tenant_model(BudgetLine, request.user, organization_field="organization").aggregate(v=Sum("committed_amount"))["v"] or Decimal("0.00")
    actual = tenant_model(BudgetLine, request.user, organization_field="organization").aggregate(v=Sum("actual_amount"))["v"] or Decimal("0.00")
    available = revised - committed - actual
    context = {
        "version_count": BudgetVersion.objects.count(),
        "ceiling_count": tenant_model(BudgetCeiling, request.user, organization_field="organization").filter(active=True).count(),
        "submission_count": tenant_model(BudgetSubmission, request.user, organization_field="organization").count(),
        "approved_budget": approved,
        "revised_budget": revised,
        "committed": committed,
        "actual": actual,
        "available": available,
        "recent_submissions": tenant_model(BudgetSubmission, request.user, organization_field="organization").select_related("organization", "version").order_by("-created_at")[:6],
    }
    return render(request, "budget/dashboard.html", context)

@login_required
def programme_list(request):
    """programme list."""
    return render(request, "budget/programme_list.html", {"items": tenant_model(Programme, request.user, organization_field="organization").select_related("organization", "parent")})

@login_required
def programme_create(request):
    """programme create."""
    # Creates a new record/document in controlled initial state.
    form = ProgrammeForm(request.POST or None)
    if form.is_valid():
        item = form.save()
        create_audit(request.user, "create", "budget", item.code, "Programme created.", request=request)
        messages.success(request, "Programme created.")
        return redirect("budget:programme_list")
    return render(request, "budget/simple_form.html", {"form": form, "title": "New Programme"})

@login_required
def version_list(request):
    """version list."""
    return render(request, "budget/version_list.html", {"items": BudgetVersion.objects.select_related("fiscal_year", "created_by")})

@login_required
def version_create(request):
    """version create."""
    # Creates a new record/document in controlled initial state.
    form = BudgetVersionForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.created_by = request.user
        item.save()
        create_audit(request.user, "create", "budget", str(item), "Budget version created.", request=request)
        messages.success(request, "Budget version created.")
        return redirect("budget:version_detail", pk=item.pk)
    return render(request, "budget/simple_form.html", {"form": form, "title": "New Budget Version"})

@login_required
def version_detail(request, pk):
    """version detail."""
    item = get_object_or_404(BudgetVersion.objects.select_related("fiscal_year", "created_by"), pk=pk)
    lines = item.lines.select_related("organization", "programme", "account")
    return render(request, "budget/version_detail.html", {"item": item, "lines": lines})

@login_required
def line_create(request, version_pk):
    """line create."""
    # Creates a new record/document in controlled initial state.
    version = get_object_or_404(BudgetVersion, pk=version_pk)
    if version.status == "locked":
        messages.error(request, "This budget version is locked and cannot be changed.")
        return redirect("budget:version_detail", pk=version.pk)
    form = BudgetLineForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.version = version
        item.full_clean()
        item.save()
        create_audit(request.user, "create", "budget", str(item), "Budget line created.", request=request)
        messages.success(request, "Budget line added.")
        return redirect("budget:version_detail", pk=version.pk)
    return render(request, "budget/simple_form.html", {"form": form, "title": f"Add Budget Line - {version}"})

@login_required
def ceiling_list(request):
    """ceiling list."""
    return render(request, "budget/ceiling_list.html", {"items": tenant_model(BudgetCeiling, request.user, organization_field="organization").select_related("fiscal_year", "organization", "account", "programme")})

@login_required
def ceiling_create(request):
    """ceiling create."""
    # Creates a new record/document in controlled initial state.
    form = BudgetCeilingForm(request.POST or None)
    if form.is_valid():
        item = form.save()
        create_audit(request.user, "create", "budget", str(item), "Budget ceiling created.", request=request)
        messages.success(request, "Budget ceiling created.")
        return redirect("budget:ceiling_list")
    return render(request, "budget/simple_form.html", {"form": form, "title": "New Budget Ceiling"})

@login_required
def submission_list(request):
    """submission list."""
    return render(request, "budget/submission_list.html", {"items": tenant_model(BudgetSubmission, request.user, organization_field="organization").select_related("organization", "version", "submitted_by")})

@login_required
def submission_create(request):
    """submission create."""
    # Creates a new record/document in controlled initial state.
    form = BudgetSubmissionForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.submitted_by = request.user
        item.save()
        create_audit(request.user, "create", "budget", item.reference, "Budget submission created.", request=request)
        messages.success(request, f"Submission {item.reference} created.")
        return redirect("budget:submission_list")
    return render(request, "budget/simple_form.html", {"form": form, "title": "New Budget Submission"})

@login_required
def submission_submit(request, pk):
    """submission submit."""
    # Submission moves record into approval workflow after validation checks.
    item = get_object_or_404(tenant_model(BudgetSubmission, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST" and item.status in ["draft", "returned"]:
        item.status = "submitted"
        item.submitted_at = timezone.now()
        item.save(update_fields=["status", "submitted_at"])
        submit_for_approval(item, request.user, f"Budget Submission - {item.organization}", item.total_proposed)
        create_audit(request.user, "update", "budget", item.reference, "Budget submission submitted for approval.", request=request)
        messages.success(request, "Budget submission sent for approval.")
    return redirect("budget:submission_list")

@login_required
def appropriation_list(request):
    """appropriation list."""
    return render(request, "budget/appropriation_list.html", {"items": tenant_model(Appropriation, request.user, organization_field="organization").select_related("version", "organization")})

@login_required
def appropriation_create(request):
    """appropriation create."""
    # Creates a new record/document in controlled initial state.
    form = AppropriationForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.created_by = request.user
        item.save()
        create_audit(request.user, "create", "budget", item.reference, "Appropriation created.", request=request)
        messages.success(request, f"Appropriation {item.reference} created.")
        return redirect("budget:appropriation_list")
    return render(request, "budget/simple_form.html", {"form": form, "title": "New Appropriation"})

@login_required
def release_list(request):
    """release list."""
    # Release executes the financial action (e.g. cash/budget effect) after checks.
    return render(request, "budget/release_list.html", {"items": tenant_model(BudgetRelease, request.user, organization_field="organization").select_related("fiscal_year", "organization", "period_from", "period_to")})

@login_required
def release_create(request):
    """release create."""
    # Creates a new record/document in controlled initial state.
    form = BudgetReleaseForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.created_by = request.user
        item.full_clean()
        item.save()
        create_audit(request.user, "create", "budget", item.reference, "Budget release created.", request=request)
        messages.success(request, f"Budget release {item.reference} created.")
        return redirect("budget:release_list")
    return render(request, "budget/simple_form.html", {"form": form, "title": "New Budget Release"})

@login_required
def virement_list(request):
    """virement list."""
    return render(request, "budget/virement_list.html", {"items": tenant_model(VirementRequest, request.user, organization_field="organization").select_related("organization", "source_line", "destination_line")})

@login_required
def virement_create(request):
    """virement create."""
    # Creates a new record/document in controlled initial state.
    form = VirementRequestForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.requested_by = request.user
        item.full_clean()
        item.save()
        create_audit(request.user, "create", "budget", item.reference, "Virement request created.", request=request)
        messages.success(request, f"Virement {item.reference} created.")
        return redirect("budget:virement_list")
    return render(request, "budget/simple_form.html", {"form": form, "title": "New Virement Request"})

@login_required
@transaction.atomic
def virement_submit(request, pk):
    """virement submit."""
    # Submission moves record into approval workflow after validation checks.
    item = get_object_or_404(tenant_model(VirementRequest, request.user, organization_field="organization").select_for_update(), pk=pk)
    if request.method == "POST" and item.status == "draft":
        item.status = "submitted"
        item.save(update_fields=["status"])
        submit_for_approval(item, request.user, "Budget Virement", item.amount)
        messages.success(request, "Virement submitted for approval.")
    return redirect("budget:virement_list")

@login_required
def virement_approve(request, pk):
    """virement approve."""
    # Approval step enforces status/permission/segregation rules before state change.
    item = get_object_or_404(tenant_model(VirementRequest, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST" and _can_manage_budget(request.user) and item.status == "submitted":
        approve_virement(item, request.user)
        create_audit(request.user, "approve", "budget", item.reference, "Virement approved and budget lines updated.", request=request)
        messages.success(request, "Virement approved and applied to the budget.")
    return redirect("budget:virement_list")

@login_required
def supplementary_list(request):
    """supplementary list."""
    return render(request, "budget/supplementary_list.html", {"items": tenant_model(SupplementaryBudget, request.user, organization_field="organization").select_related("organization", "budget_line")})

@login_required
def supplementary_create(request):
    """supplementary create."""
    # Creates a new record/document in controlled initial state.
    form = SupplementaryBudgetForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.requested_by = request.user
        item.full_clean()
        item.save()
        messages.success(request, f"Supplementary request {item.reference} created.")
        return redirect("budget:supplementary_list")
    return render(request, "budget/simple_form.html", {"form": form, "title": "New Supplementary Budget Request"})

@login_required
@transaction.atomic
def supplementary_submit(request, pk):
    """supplementary submit."""
    # Submission moves record into approval workflow after validation checks.
    item = get_object_or_404(tenant_model(SupplementaryBudget, request.user, organization_field="organization").select_for_update(), pk=pk)
    if request.method == "POST" and item.status == "draft":
        item.status = "submitted"
        item.save(update_fields=["status"])
        submit_for_approval(item, request.user, "Supplementary Budget", item.amount)
        messages.success(request, "Supplementary budget submitted for approval.")
    return redirect("budget:supplementary_list")

@login_required
def supplementary_approve(request, pk):
    """supplementary approve."""
    # Approval step enforces status/permission/segregation rules before state change.
    item = get_object_or_404(tenant_model(SupplementaryBudget, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST" and _can_manage_budget(request.user) and item.status == "submitted":
        approve_supplementary(item, request.user)
        create_audit(request.user, "approve", "budget", item.reference, "Supplementary budget approved and applied.", request=request)
        messages.success(request, "Supplementary budget approved and applied to the budget line.")
    return redirect("budget:supplementary_list")


@login_required
def warrant_release_list(request):
    """warrant release list."""
    # Release executes the financial action (e.g. cash/budget effect) after checks.
    qs = tenant_model(WarrantRelease, request.user, organization_field="organization").select_related("fiscal_year", "organization", "budget_line").order_by("-release_date", "-id")
    fy = request.GET.get("fiscal_year")
    if fy: qs = qs.filter(fiscal_year_id=fy)
    return render(request, "budget/warrant_release_list.html", {"items": qs[:1000], "fiscal_year": fy})

@login_required
def budget_actual_list(request):
    """budget actual list."""
    qs = BudgetActual.objects.select_related("fiscal_year", "organization", "account", "budget_line").order_by("-fiscal_year_id", "organization__code", "account__code")
    fy = request.GET.get("fiscal_year")
    if fy: qs = qs.filter(fiscal_year_id=fy)
    tx = request.GET.get("tx")
    if tx: qs = qs.filter(transaction_type=tx)
    return render(request, "budget/budget_actual_list.html", {"items": qs[:1000], "fiscal_year": fy, "tx": tx})


@login_required
def sub_budget_list(request):
    """sub budget list."""
    items = tenant_model(SubBudget, request.user, organization_field="organization").select_related("version", "organization", "programme", "parent")
    return render(request, "budget/sub_budget_list.html", {"items": items})


@login_required
def sub_budget_create(request, version_pk=None):
    """sub budget create."""
    version = None
    if version_pk:
        version = get_object_or_404(BudgetVersion, pk=version_pk)
    form = SubBudgetForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.created_by = request.user
        if version:
            item.version = version
        item.full_clean()
        item.save()
        create_audit(request.user, "create", "budget", str(item), "Sub-budget created.", request=request)
        messages.success(request, f"Sub-budget {item.code} created.")
        return redirect("budget:sub_budget_list")
    return render(request, "budget/simple_form.html", {"form": form, "title": "New Sub-Budget"})


@login_required
def sub_budget_detail(request, pk):
    """sub budget detail."""
    item = get_object_or_404(
        tenant_model(SubBudget, request.user, organization_field="organization").select_related("version", "organization", "programme", "parent"),
        pk=pk
    )
    children = item.children.all()
    entities = item.entities.select_related("organization", "account")
    lines = BudgetLine.objects.filter(sub_budget=item).select_related("organization", "account")
    return render(request, "budget/sub_budget_detail.html", {
        "item": item, "children": children, "entities": entities, "lines": lines
    })


@login_required
def sub_sub_budget_entity_list(request):
    """sub sub budget entity list."""
    items = tenant_model(SubSubBudgetEntity, request.user, organization_field="organization").select_related("sub_budget", "organization", "account")
    return render(request, "budget/sub_sub_budget_entity_list.html", {"items": items})


@login_required
def sub_sub_budget_entity_create(request, sub_budget_pk=None):
    """sub sub budget entity create."""
    sub_budget = None
    if sub_budget_pk:
        sub_budget = get_object_or_404(SubBudget, pk=sub_budget_pk)
    form = SubSubBudgetEntityForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        if sub_budget:
            item.sub_budget = sub_budget
        item.full_clean()
        item.save()
        create_audit(request.user, "create", "budget", str(item), "Sub-sub-budget entity created.", request=request)
        messages.success(request, f"Sub-sub-budget entity {item.code} created.")
        return redirect("budget:sub_sub_budget_entity_list")
    return render(request, "budget/simple_form.html", {"form": form, "title": "New Sub-Sub-Budget Entity"})
