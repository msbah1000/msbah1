"""Module: views."""
from core.tenancy import tenant_model
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Sum
from django.shortcuts import get_object_or_404, redirect, render
from .forms import *
from .models import *
from .services import _seq, approve_variation, approve_extension, calculate_performance, certify_payment, close_contract

@login_required
def dashboard(request):
    """Handle dashboard."""
    contracts = tenant_model(Contract, request.user, organization_field="organization").all()
    return render(request, "contracts/dashboard.html", {
        "contracts": contracts.count(),
        "active": contracts.filter(status="active").count(),
        "value": contracts.aggregate(v=Sum("contract_value"))["v"] or 0,
        "claims": tenant_model(ContractClaim, request.user, organization_field="contract__organization").exclude(status__in=["settled","rejected"]).count(),
        "disputes": tenant_model(ContractDispute, request.user, organization_field="contract__organization").exclude(status__in=["resolved","closed"]).count(),
        "frameworks": tenant_model(FrameworkAgreement, request.user, organization_field="organization").filter(status="active").count(),
        "supplier_score": tenant_model(SupplierPerformanceReview, request.user, organization_field="contract__organization").aggregate(v=Avg("overall_score"))["v"] or 0,
        "recent": contracts.select_related("supplier","organization")[:8],
    })

def _simple(request, form_cls, title, redirect_name, setup=None):
    """Handle simple."""
    form = form_cls(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        if setup: setup(item)
        item.save()
        messages.success(request, f"{title} saved.")
        return redirect(redirect_name)
    return render(request, "contracts/simple_form.html", {"form":form,"title":title})

@login_required
def contract_list(request): return render(request,"contracts/contract_list.html",{"items":tenant_model(Contract, request.user, organization_field="organization").select_related("supplier","organization")})
@login_required
def contract_create(request):
    """Handle contract create."""
    return _simple(request,ContractForm,"Contract","contracts:contract_list",lambda x:setattr(x,"reference",_seq("CON")))
@login_required
def contract_detail(request,pk): return render(request,"contracts/contract_detail.html",{"item":get_object_or_404(tenant_model(Contract, request.user, organization_field="organization"),pk=pk)})
@login_required
def contract_close(request,pk):
    """Handle contract close."""
    item=get_object_or_404(tenant_model(Contract, request.user, organization_field="organization"),pk=pk)
    if request.method=="POST":
        try: close_contract(item,request.user); messages.success(request,"Contract closed.")
        except Exception as e: messages.error(request,str(e))
    return redirect("contracts:contract_detail",pk=pk)

@login_required
def milestone_create(request):
    """Handle milestone create."""
    return _simple(request,ContractMilestoneForm,"Contract Milestone","contracts:contract_list")
@login_required
def guarantee_create(request):
    """Handle guarantee create."""
    return _simple(request,ContractGuaranteeForm,"Contract Guarantee","contracts:contract_list")

@login_required
def variation_list(request): return render(request,"contracts/variation_list.html",{"items":tenant_model(ContractVariation, request.user, organization_field="contract__organization").select_related("contract")})
@login_required
def variation_create(request):
    """Handle variation create."""
    return _simple(request,ContractVariationForm,"Contract Variation","contracts:variation_list",
                   lambda x:(setattr(x,"reference",_seq("VAR")),setattr(x,"requested_by",request.user),setattr(x,"status","submitted")))
@login_required
def variation_approve(request,pk):
    """Handle variation approve."""
    item=get_object_or_404(tenant_model(ContractVariation, request.user, organization_field="contract__organization"),pk=pk)
    if request.method=="POST":
        approve_variation(item,request.user); messages.success(request,"Variation approved.")
    return redirect("contracts:variation_list")

@login_required
def extension_list(request): return render(request,"contracts/extension_list.html",{"items":tenant_model(ContractExtension, request.user, organization_field="contract__organization").select_related("contract")})
@login_required
def extension_create(request):
    """Handle extension create."""
    return _simple(request,ContractExtensionForm,"Contract Extension","contracts:extension_list",
                   lambda x:(setattr(x,"reference",_seq("EXT")),setattr(x,"requested_by",request.user),setattr(x,"status","draft")))
@login_required
def extension_approve(request,pk):
    """Handle extension approve."""
    item=get_object_or_404(tenant_model(ContractExtension, request.user, organization_field="contract__organization"),pk=pk)
    if request.method=="POST":
        try: approve_extension(item,request.user); messages.success(request,"Extension approved.")
        except Exception as e: messages.error(request,str(e))
    return redirect("contracts:extension_list")

@login_required
def claim_list(request): return render(request,"contracts/claim_list.html",{"items":tenant_model(ContractClaim, request.user, organization_field="contract__organization").select_related("contract")})
@login_required
def claim_create(request): return _simple(request,ContractClaimForm,"Contract Claim","contracts:claim_list",lambda x:setattr(x,"reference",_seq("CLM")))
@login_required
def dispute_list(request): return render(request,"contracts/dispute_list.html",{"items":tenant_model(ContractDispute, request.user, organization_field="contract__organization").select_related("contract")})
@login_required
def dispute_create(request): return _simple(request,ContractDisputeForm,"Contract Dispute","contracts:dispute_list",lambda x:setattr(x,"reference",_seq("DSP")))

@login_required
def certificate_list(request): return render(request,"contracts/certificate_list.html",{"items":tenant_model(PaymentCertificate, request.user, organization_field="contract__organization").select_related("contract","milestone")})
@login_required
def certificate_create(request):
    """Handle certificate create."""
    form=PaymentCertificateForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False); item.reference=_seq("CERT"); item.certified_by=request.user
        try: certify_payment(item,request.user); messages.success(request,"Payment certificate created."); return redirect("contracts:certificate_list")
        except Exception as e: form.add_error(None,str(e))
    return render(request,"contracts/simple_form.html",{"form":form,"title":"Payment Certificate"})

@login_required
def performance_list(request): return render(request,"contracts/performance_list.html",{"items":tenant_model(SupplierPerformanceReview, request.user, organization_field="contract__organization").select_related("contract__supplier")})
@login_required
def performance_create(request):
    """Handle performance create."""
    form=SupplierPerformanceReviewForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False); item.reviewed_by=request.user
        try: item.full_clean(); item.save(); calculate_performance(item); messages.success(request,"Supplier performance review saved."); return redirect("contracts:performance_list")
        except Exception as e: form.add_error(None,str(e))
    return render(request,"contracts/simple_form.html",{"form":form,"title":"Supplier Performance Review"})

@login_required
def framework_list(request): return render(request,"contracts/framework_list.html",{"items":tenant_model(FrameworkAgreement, request.user, organization_field="organization").select_related("organization")})
@login_required
def framework_create(request):
    """Handle framework create."""
    return _simple(request,FrameworkAgreementForm,"Framework Agreement","contracts:framework_list",
                   lambda x:(setattr(x,"reference",_seq("FWA")),setattr(x,"created_by",request.user)))
@login_required
def framework_supplier_create(request): return _simple(request,FrameworkSupplierForm,"Framework Supplier","contracts:framework_list")
