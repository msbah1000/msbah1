"""Module: views.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpResponse
from django.shortcuts import redirect, render

from .forms import UploadDataForm
from .models import DataExchangeJob
from .registry import DATASETS
from .services import build_template, build_export, import_dataset

def can_exchange(user):
    """can exchange."""
    return user.is_superuser or user.is_staff or user.has_perm("data_exchange.add_dataexchangejob")

@login_required
def dashboard(request):
    """dashboard."""
    return render(request, "data_exchange/dashboard.html", {
        "datasets": DATASETS,
        "recent_jobs": DataExchangeJob.objects.select_related("performed_by")[:15],
    })

@login_required
@user_passes_test(can_exchange)
def upload(request, dataset):
    """upload."""
    if dataset not in DATASETS:
        messages.error(request, "Unknown data set.")
        return redirect("data_exchange:dashboard")

    form = UploadDataForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            job = import_dataset(
                dataset,
                form.cleaned_data["file"],
                request.user,
                dry_run=form.cleaned_data["dry_run"],
            )
            if job.failed_rows:
                messages.warning(request, f"Import finished: {job.successful_rows} successful, {job.failed_rows} failed.")
            else:
                action = "Validation" if form.cleaned_data["dry_run"] else "Import"
                messages.success(request, f"{action} completed successfully for {job.successful_rows} row(s).")
            return redirect("data_exchange:job_detail", pk=job.pk)
        except Exception as exc:
            messages.error(request, str(exc))

    return render(request, "data_exchange/upload.html", {
        "form": form,
        "dataset_key": dataset,
        "dataset": DATASETS[dataset],
    })

@login_required
def template_download(request, dataset):
    """template download."""
    if dataset not in DATASETS:
        return redirect("data_exchange:dashboard")
    bio = build_template(dataset)
    response = HttpResponse(
        bio.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="GIFMIS_{dataset}_import_template.xlsx"'
    return response

@login_required
def export_download(request, dataset):
    """export download."""
    if dataset not in DATASETS:
        return redirect("data_exchange:dashboard")
    bio = build_export(dataset)
    response = HttpResponse(
        bio.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="GIFMIS_{dataset}_export.xlsx"'
    return response

@login_required
def job_detail(request, pk):
    """job detail."""
    job = DataExchangeJob.objects.get(pk=pk)
    return render(request, "data_exchange/job_detail.html", {"job":job, "dataset":DATASETS.get(job.dataset)})
