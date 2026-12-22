"""Module: views."""
from core.tenancy import tenant_model
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Sum
from .forms import *
from .models import *
from .services import _seq, issue_assessment, allocate_payment, refresh_arrears, assess_customs, update_bank_reconciliation

@login_required
def dashboard(request):
    """Handle dashboard."""
    refresh_arrears()
    assessments = tenant_model(TaxAssessment, request.user, organization_field="organization").all()
    payments = RevenuePayment.objects.all()
    return render(request, "revenue_admin/dashboard.html", {
        "taxpayers": Taxpayer.objects.filter(active=True).count(),
        "assessments": assessments.count(),
        "assessed_total": assessments.aggregate(v=Sum("total_due"))["v"] or 0,
        "paid_total": payments.aggregate(v=Sum("amount"))["v"] or 0,
        "arrears": RevenueArrear.objects.filter(status__in=["open","under_recovery"]).aggregate(v=Sum("outstanding_amount"))["v"] or 0,
        "refunds": RevenueRefund.objects.filter(status__in=["submitted","approved"]).count(),
        "recent": assessments.select_related("taxpayer","revenue_type")[:8],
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
    return render(request, "revenue_admin/simple_form.html", {"form":form,"title":title})

@login_required
def taxpayer_list(request): return render(request,"revenue_admin/taxpayer_list.html",{"items":Taxpayer.objects.all()})
@login_required
def taxpayer_create(request): return _simple(request,TaxpayerForm,"New Taxpayer","revenue_admin:taxpayer_list")
@login_required
def revenue_type_list(request): return render(request,"revenue_admin/revenue_type_list.html",{"items":RevenueType.objects.all()})
@login_required
def revenue_type_create(request): return _simple(request,RevenueTypeForm,"New Revenue Type","revenue_admin:revenue_type_list")
@login_required
def declaration_list(request): return render(request,"revenue_admin/declaration_list.html",{"items":TaxDeclaration.objects.select_related("taxpayer","revenue_type","fiscal_year")})
@login_required
def declaration_create(request):
    """Handle declaration create."""
    return _simple(request,TaxDeclarationForm,"New Tax Declaration","revenue_admin:declaration_list",
                   lambda x:(setattr(x,"reference",_seq("DECL",x.fiscal_year)),setattr(x,"submitted_by",request.user),setattr(x,"status","submitted")))
@login_required
def assessment_list(request):
    """Handle assessment list."""
    refresh_arrears()
    return render(request,"revenue_admin/assessment_list.html",{"items":tenant_model(TaxAssessment, request.user, organization_field="organization").select_related("taxpayer","revenue_type","organization")})
@login_required
def assessment_create(request):
    """Handle assessment create."""
    form=TaxAssessmentForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False); item.reference=_seq("TAXA"); item.issued_by=request.user
        item.total_due=item.principal_amount+item.penalty_amount+item.interest_amount; item.save(); issue_assessment(item,request.user)
        messages.success(request,f"Assessment {item.reference} issued."); return redirect("revenue_admin:assessment_list")
    return render(request,"revenue_admin/simple_form.html",{"form":form,"title":"Tax Assessment"})
@login_required
def payment_list(request): return render(request,"revenue_admin/payment_list.html",{"items":RevenuePayment.objects.select_related("taxpayer","bank_account")})
@login_required
def payment_create(request):
    """Handle payment create."""
    return _simple(request,RevenuePaymentForm,"Revenue Payment","revenue_admin:payment_list",
                   lambda x:(setattr(x,"reference",_seq("RVP")),setattr(x,"recorded_by",request.user)))
@login_required
def payment_allocate(request,pk):
    """Handle payment allocate."""
    payment=get_object_or_404(RevenuePayment,pk=pk)
    if request.method=="POST":
        try:
            assessment=get_object_or_404(tenant_model(TaxAssessment, request.user, organization_field="organization"),pk=request.POST.get("assessment"))
            allocate_payment(payment,assessment,Decimal(request.POST.get("amount","0")),request.user); messages.success(request,"Payment allocated.")
        except Exception as e: messages.error(request,str(e))
    return redirect("revenue_admin:payment_list")
@login_required
def customs_list(request): return render(request,"revenue_admin/customs_list.html",{"items":CustomsEntry.objects.select_related("taxpayer")})
@login_required
def customs_create(request):
    """Handle customs create."""
    form=CustomsEntryForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False); item.reference=_seq("CUS"); item.created_by=request.user
        item.total_due=item.duty_amount+item.vat_amount+item.excise_amount+item.other_charges; item.save(); assess_customs(item)
        messages.success(request,"Customs entry assessed."); return redirect("revenue_admin:customs_list")
    return render(request,"revenue_admin/simple_form.html",{"form":form,"title":"Customs Entry"})
@login_required
def nontax_list(request): return render(request,"revenue_admin/nontax_list.html",{"items":tenant_model(NonTaxRevenueBill, request.user, organization_field="organization").select_related("organization","revenue_type")})
@login_required
def nontax_create(request):
    """Handle nontax create."""
    return _simple(request,NonTaxRevenueBillForm,"Non-Tax Revenue Bill","revenue_admin:nontax_list",
                   lambda x:(setattr(x,"reference",_seq("NTR")),setattr(x,"issued_by",request.user),setattr(x,"status","issued")))
@login_required
def refund_list(request): return render(request,"revenue_admin/refund_list.html",{"items":RevenueRefund.objects.select_related("taxpayer","revenue_type")})
@login_required
def refund_create(request):
    """Handle refund create."""
    return _simple(request,RevenueRefundForm,"Revenue Refund Request","revenue_admin:refund_list",
                   lambda x:(setattr(x,"reference",_seq("REF")),setattr(x,"requested_by",request.user),setattr(x,"status","submitted")))
@login_required
def exemption_list(request): return render(request,"revenue_admin/exemption_list.html",{"items":RevenueExemption.objects.select_related("taxpayer","revenue_type")})
@login_required
def exemption_create(request):
    """Handle exemption create."""
    return _simple(request,RevenueExemptionForm,"Revenue Exemption","revenue_admin:exemption_list",
                   lambda x:setattr(x,"reference",_seq("EXM")))
@login_required
def forecast_list(request): return render(request,"revenue_admin/forecast_list.html",{"items":tenant_model(RevenueForecast, request.user, organization_field="organization").select_related("fiscal_year","revenue_type","organization")})
@login_required
def forecast_create(request): return _simple(request,RevenueForecastForm,"Revenue Forecast","revenue_admin:forecast_list")
@login_required
def reconciliation_list(request): return render(request,"revenue_admin/reconciliation_list.html",{"items":RevenueBankReconciliation.objects.select_related("bank_account")})
@login_required
def reconciliation_create(request):
    """Handle reconciliation create."""
    form=RevenueBankReconciliationForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False); item.reference=_seq("RREC"); item.prepared_by=request.user; item.difference=item.bank_amount-item.system_amount; item.save(); update_bank_reconciliation(item)
        messages.success(request,"Revenue bank reconciliation created."); return redirect("revenue_admin:reconciliation_list")
    return render(request,"revenue_admin/simple_form.html",{"form":form,"title":"Revenue Bank Reconciliation"})
