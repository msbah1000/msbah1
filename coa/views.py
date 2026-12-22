"""Module: views.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count
from django.shortcuts import get_object_or_404, redirect, render

from core.tenancy import tenant_queryset, restrict_organization_field
from .models import (
    Account, AccountingDimension, ChartOfAccountsVersion,
    ClassificationCrosswalk, CodingBlockTemplate,
    GovernmentCodingBlock,
)
from .forms import (
    AccountForm, DimensionForm, CoAVersionForm,
    CrosswalkForm, CodingBlockTemplateForm,
    GovernmentCodingBlockForm,
)

@login_required
def dashboard(request):
    """dashboard."""
    return render(request,"coa/dashboard.html",{
        "accounts":Account.objects.filter(active=True).count(),
        "posting_accounts":Account.objects.filter(active=True,posting_allowed=True).count(),
        "control_accounts":Account.objects.filter(active=True,is_control_account=True).count(),
        "dimensions":AccountingDimension.objects.filter(active=True).count(),
        "versions":ChartOfAccountsVersion.objects.count(),
        "templates":CodingBlockTemplate.objects.filter(active=True).count(),
    })

@login_required
def list_view(request):
    """list view."""
    q=request.GET.get("q","").strip()
    items=Account.objects.select_related("parent","coa_version")
    if q:
        items=items.filter(
            Q(code__icontains=q)|Q(name__icontains=q)|
            Q(gfs_code__icontains=q)|Q(ipsas_mapping__icontains=q)
        )
    return render(request,"coa/list.html",{"items":items,"q":q})

@login_required
def form_view(request,pk=None):
    """form view."""
    obj=get_object_or_404(Account,pk=pk) if pk else None
    form=AccountForm(request.POST or None,instance=obj)
    if form.is_valid():
        item=form.save(commit=False)
        item.full_clean()
        item.save()
        messages.success(request,"Account saved.")
        return redirect("coa:list")
    return render(request,"coa/form.html",{"form":form,"item":obj})

@login_required
def dimension_list(request):
    """dimension list."""
    dtype=request.GET.get("type","").strip()
    qs=AccountingDimension.objects.select_related("organization","parent")
    if dtype:
        qs=qs.filter(dimension_type=dtype)
    # Government-wide dimensions are visible to all. MDA-specific values are visible only to that MDA.
    if not request.user.is_superuser:
        org=request.user.organization
        qs=qs.filter(Q(organization__isnull=True)|Q(organization=org))
    return render(request,"coa/dimension_list.html",{
        "items":qs,"dimension_types":AccountingDimension.TYPES,"selected_type":dtype
    })

@login_required
def dimension_create(request):
    """dimension create."""
    form=DimensionForm(request.POST or None)
    if not request.user.is_superuser and "organization" in form.fields:
        org=request.user.organization
        form.fields["organization"].queryset=form.fields["organization"].queryset.filter(pk=org.pk)
        form.fields["organization"].initial=org.pk
    if form.is_valid():
        item=form.save(commit=False)
        if not request.user.is_superuser:
            item.organization=request.user.organization
        item.full_clean()
        item.save()
        messages.success(request,"Accounting classification saved.")
        return redirect("coa:dimension_list")
    return render(request,"coa/form.html",{"form":form,"title":"New Accounting Classification"})

@login_required
def version_list(request):
    """version list."""
    return render(request,"coa/version_list.html",{"items":ChartOfAccountsVersion.objects.all()})

@login_required
def version_create(request):
    """version create."""
    form=CoAVersionForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False)
        item.full_clean()
        item.save()
        messages.success(request,"Chart of Accounts version saved.")
        return redirect("coa:version_list")
    return render(request,"coa/form.html",{"form":form,"title":"Chart of Accounts Version"})

@login_required
def crosswalk_list(request):
    """crosswalk list."""
    return render(request,"coa/crosswalk_list.html",{
        "items":ClassificationCrosswalk.objects.select_related("account","dimension")
    })

@login_required
def crosswalk_create(request):
    """crosswalk create."""
    form=CrosswalkForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False)
        item.full_clean()
        item.save()
        messages.success(request,"Classification crosswalk saved.")
        return redirect("coa:crosswalk_list")
    return render(request,"coa/form.html",{"form":form,"title":"Classification Crosswalk"})

@login_required
def template_list(request):
    """template list."""
    return render(request,"coa/template_list.html",{"items":CodingBlockTemplate.objects.all()})

@login_required
def template_create(request):
    """template create."""
    form=CodingBlockTemplateForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request,"Coding block template saved.")
        return redirect("coa:template_list")
    return render(request,"coa/form.html",{"form":form,"title":"Coding Block Template"})

@login_required
def coding_block_list(request):
    """coding block list."""
    qs=GovernmentCodingBlock.objects.select_related(
        "organization","account","fund","programme","project","function",
        "economic","funding_source","location","cost_centre","counterparty"
    )
    qs=tenant_queryset(qs,request.user,organization_field="organization")
    return render(request,"coa/coding_block_list.html",{"items":qs})

@login_required
def coding_block_create(request):
    """coding block create."""
    form=GovernmentCodingBlockForm(request.POST or None)
    restrict_organization_field(form,request.user)
    if form.is_valid():
        item=form.save(commit=False)
        if not request.user.is_superuser:
            item.organization=request.user.organization
        item.full_clean()
        item.save()
        messages.success(request,f"Coding block {item.code_string} saved.")
        return redirect("coa:coding_block_list")
    return render(request,"coa/form.html",{"form":form,"title":"Government Coding Block"})
