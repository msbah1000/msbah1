"""Module: views."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from .forms import *
from .models import *
from .services import _seq, calculate_retirement, approve_retirement, calculate_gratuity, post_contribution, calculate_pension_payroll, approve_pension_payroll, create_payment_batch

@login_required
def dashboard(request):
    """Handle dashboard."""
    return render(request, "pensions/dashboard.html", {
        "members": PensionMember.objects.count(),
        "active_members": PensionMember.objects.filter(status="active").count(),
        "retired_members": PensionMember.objects.filter(status="retired").count(),
        "pending_cases": RetirementCase.objects.filter(status__in=["draft","submitted","verified"]).count(),
        "monthly_pension": RetirementCase.objects.filter(status="approved").aggregate(v=Sum("monthly_pension"))["v"] or 0,
        "gratuity_total": GratuityCase.objects.filter(status__in=["approved","paid"]).aggregate(v=Sum("amount"))["v"] or 0,
        "recent": RetirementCase.objects.select_related("member__employee")[:8],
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
    return render(request, "pensions/simple_form.html", {"form":form,"title":title})

@login_required
def scheme_list(request): return render(request,"pensions/scheme_list.html",{"items":PensionScheme.objects.all()})
@login_required
def scheme_create(request): return _simple(request,PensionSchemeForm,"Pension Scheme","pensions:scheme_list")
@login_required
def member_list(request): return render(request,"pensions/member_list.html",{"items":PensionMember.objects.select_related("employee","scheme")})
@login_required
def member_create(request): return _simple(request,PensionMemberForm,"Pension Member","pensions:member_list")
@login_required
def contribution_list(request): return render(request,"pensions/contribution_list.html",{"items":ContributionRecord.objects.select_related("member__employee","payroll_run")})
@login_required
def contribution_create(request):
    """Handle contribution create."""
    form=ContributionRecordForm(request.POST or None)
    if form.is_valid():
        item=form.save()
        try: post_contribution(item); messages.success(request,"Contribution posted."); return redirect("pensions:contribution_list")
        except Exception as e: form.add_error(None,str(e))
    return render(request,"pensions/simple_form.html",{"form":form,"title":"Contribution Record"})
@login_required
def retirement_list(request): return render(request,"pensions/retirement_list.html",{"items":RetirementCase.objects.select_related("member__employee","member__scheme")})
@login_required
def retirement_create(request):
    """Handle retirement create."""
    form=RetirementCaseForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False); item.reference=_seq("RET"); item.prepared_by=request.user; item.status="submitted"; item.save(); calculate_retirement(item)
        messages.success(request,"Retirement case created."); return redirect("pensions:retirement_list")
    return render(request,"pensions/simple_form.html",{"form":form,"title":"Retirement Case"})
@login_required
def retirement_approve(request,pk):
    """Handle retirement approve."""
    item=get_object_or_404(RetirementCase,pk=pk)
    if request.method=="POST":
        try: approve_retirement(item,request.user); messages.success(request,"Retirement case approved.")
        except Exception as e: messages.error(request,str(e))
    return redirect("pensions:retirement_list")
@login_required
def gratuity_list(request): return render(request,"pensions/gratuity_list.html",{"items":GratuityCase.objects.select_related("employee")})
@login_required
def gratuity_create(request):
    """Handle gratuity create."""
    form=GratuityCaseForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False); item.reference=_seq("GRT"); item.prepared_by=request.user; item.status="submitted"; item.save(); calculate_gratuity(item)
        messages.success(request,"Gratuity case created."); return redirect("pensions:gratuity_list")
    return render(request,"pensions/simple_form.html",{"form":form,"title":"Gratuity Case"})
@login_required
def survivor_list(request): return render(request,"pensions/survivor_list.html",{"items":SurvivorBenefit.objects.select_related("member__employee")})
@login_required
def survivor_create(request): return _simple(request,SurvivorBenefitForm,"Survivor Benefit","pensions:survivor_list",lambda x:setattr(x,"reference",_seq("SUR")))
@login_required
def deduction_list(request): return render(request,"pensions/deduction_list.html",{"items":PensionDeduction.objects.select_related("member__employee")})
@login_required
def deduction_create(request): return _simple(request,PensionDeductionForm,"Pension Deduction","pensions:deduction_list")
@login_required
def payroll_list(request): return render(request,"pensions/payroll_list.html",{"items":PensionPayrollRun.objects.select_related("period","fiscal_year")})
@login_required
def payroll_create(request):
    """Handle payroll create."""
    form=PensionPayrollRunForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False); item.reference=_seq("PPR"); item.prepared_by=request.user; item.save(); calculate_pension_payroll(item)
        messages.success(request,"Pension payroll calculated."); return redirect("pensions:payroll_list")
    return render(request,"pensions/simple_form.html",{"form":form,"title":"Pension Payroll"})
@login_required
def payroll_approve(request,pk):
    """Handle payroll approve."""
    item=get_object_or_404(PensionPayrollRun,pk=pk)
    if request.method=="POST":
        try: approve_pension_payroll(item,request.user); messages.success(request,"Pension payroll approved.")
        except Exception as e: messages.error(request,str(e))
    return redirect("pensions:payroll_list")
@login_required
def batch_list(request): return render(request,"pensions/batch_list.html",{"items":PensionPaymentBatch.objects.select_related("payroll_run","bank_account")})
@login_required
def batch_create(request):
    """Handle batch create."""
    form=PensionPaymentBatchForm(request.POST or None)
    if form.is_valid():
        proto=form.save(commit=False)
        try:
            item=create_payment_batch(proto.payroll_run,proto.bank_account,request.user); messages.success(request,"Pension payment batch created."); return redirect("pensions:batch_list")
        except Exception as e: form.add_error(None,str(e))
    return render(request,"pensions/simple_form.html",{"form":form,"title":"Pension Payment Batch"})
