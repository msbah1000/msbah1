"""Module: views.
"""
from core.tenancy import tenant_model
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from .forms import (
    DonorForm, ProjectForm, FundingAgreementForm, ProjectDisbursementForm,
    ProjectMilestoneForm, ProjectExpenditureForm, ProjectProgressReportForm
)
from .models import (
    Donor, Project, FundingAgreement, ProjectDisbursement,
    ProjectMilestone, ProjectExpenditure, ProjectProgressReport
)
from .services import _seq, next_project_code, receive_disbursement

@login_required
def dashboard(request):
    """dashboard."""
    projects = tenant_model(Project, request.user, organization_field="organization").all()
    return render(request, "projects/dashboard.html", {
        "project_count": projects.count(),
        "active_projects": projects.filter(status="active").count(),
        "donor_count": Donor.objects.filter(active=True).count(),
        "approved_budget": sum((p.approved_budget for p in projects), 0),
        "disbursed": sum((p.disbursed_total for p in projects), 0),
        "expenditure": sum((p.expenditure_total for p in projects), 0),
        "recent": projects.select_related("organization")[:8],
    })

@login_required
def donor_list(request):
    """donor list."""
    return render(request, "projects/donor_list.html", {"items":Donor.objects.all()})

@login_required
def donor_create(request):
    """donor create."""
    form = DonorForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Donor created.")
        return redirect("projects:donor_list")
    return render(request, "projects/simple_form.html", {"form":form,"title":"New Donor"})

@login_required
def project_list(request):
    """project list."""
    return render(request, "projects/project_list.html", {"items":tenant_model(Project, request.user, organization_field="organization").select_related("organization","programme")})

@login_required
def project_create(request):
    """project create."""
    form = ProjectForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.project_code = next_project_code()
        item.created_by = request.user
        try:
            item.full_clean()
            item.save()
            messages.success(request, f"Project {item.project_code} created.")
            return redirect("projects:project_detail", pk=item.pk)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "projects/simple_form.html", {"form":form,"title":"New Government Project"})

@login_required
def project_detail(request, pk):
    """project detail."""
    item = get_object_or_404(tenant_model(Project, request.user, organization_field="organization"), pk=pk)
    return render(request, "projects/project_detail.html", {"item":item})

@login_required
def agreement_create(request):
    """agreement create."""
    form = FundingAgreementForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("FUND")
        try:
            item.full_clean()
            item.save()
            messages.success(request, f"Funding agreement {item.reference} created.")
            return redirect("projects:project_detail", pk=item.project_id)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "projects/simple_form.html", {"form":form,"title":"New Funding Agreement"})

@login_required
def disbursement_create(request):
    """disbursement create."""
    form = ProjectDisbursementForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("DISB")
        item.recorded_by = request.user
        try:
            item.full_clean()
            item.save()
            messages.success(request, f"Disbursement {item.reference} recorded.")
            return redirect("projects:project_detail", pk=item.project_id)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "projects/simple_form.html", {"form":form,"title":"Project Disbursement"})

@login_required
def disbursement_receive(request, pk):
    """disbursement receive."""
    item = get_object_or_404(ProjectDisbursement, pk=pk)
    if request.method == "POST":
        try:
            receive_disbursement(item, request.user)
            messages.success(request, "Project disbursement received and Treasury balance updated.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("projects:project_detail", pk=item.project_id)

@login_required
def milestone_create(request):
    """milestone create."""
    form = ProjectMilestoneForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Project milestone saved.")
        return redirect("projects:project_detail", pk=form.instance.project_id)
    return render(request, "projects/simple_form.html", {"form":form,"title":"New Project Milestone"})

@login_required
def expenditure_create(request):
    """expenditure create."""
    form = ProjectExpenditureForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("PEXP")
        item.recorded_by = request.user
        try:
            item.full_clean()
            item.save()
            messages.success(request, f"Project expenditure {item.reference} recorded.")
            return redirect("projects:project_detail", pk=item.project_id)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "projects/simple_form.html", {"form":form,"title":"Record Project Expenditure"})

@login_required
def progress_create(request):
    """progress create."""
    form = ProjectProgressReportForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.prepared_by = request.user
        try:
            item.full_clean()
            item.save()
            messages.success(request, "Progress report saved.")
            return redirect("projects:project_detail", pk=item.project_id)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "projects/simple_form.html", {"form":form,"title":"Project Progress Report"})
