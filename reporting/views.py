"""Module: views.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404,redirect,render
from django.utils import timezone
from ledger.models import FiscalYear
from organizations.models import OrganizationUnit
from core.tenancy import is_agd_user
from core.sequences import next_reference
from .models import ConsolidationGroup,ConsolidationRun,ConsolidationAdjustment,FinancialStatementLine,InterEntityTransaction,ConsolidationCertification
from .forms import ConsolidationGroupForm,ConsolidationRunForm,ConsolidationAdjustmentForm,FinancialStatementLineForm,ConsolidationCertificationForm
from .services import (
    trial_balance,statement_of_financial_performance,statement_of_financial_position,
    budget_execution,treasury_cash_position,revenue_summary,payroll_summary,
    asset_summary,project_summary,debt_summary,advances_summary,executive_snapshot,
    mapped_financial_statement,budget_vs_actual_statutory,prepare_consolidation,
    consolidated_trial_balance,consolidated_financial_statement,detect_inter_entity_transactions,
    auto_match_inter_entity,review_consolidation,approve_consolidation,
)

def _filters(request):
    """filters."""
    fy=None;org=None
    fy_id=request.GET.get('fiscal_year');org_id=request.GET.get('organization')
    if fy_id: fy=FiscalYear.objects.filter(pk=fy_id).first()
    if is_agd_user(request.user) or request.user.is_superuser:
        if org_id: org=OrganizationUnit.objects.filter(pk=org_id).first()
        organizations=OrganizationUnit.objects.filter(active=True)
    else:
        org=request.user.organization
        organizations=OrganizationUnit.objects.filter(pk=org.pk) if org else OrganizationUnit.objects.none()
    return fy,org,{'fiscal_years':FiscalYear.objects.all(),'organizations':organizations,'selected_fy':fy,'selected_org':org}

def _central(request):
    """central."""
    if request.user.is_superuser or is_agd_user(request.user): return None
    messages.error(request,'Consolidated Government reporting is restricted to AGD / authorized central users.')
    return redirect('reporting:dashboard')

@login_required
def dashboard(request):
    """dashboard."""
    fy,org,context=_filters(request);context['snapshot']=executive_snapshot(fy,org)
    return render(request,'reporting/dashboard.html',context)
@login_required
def trial_balance_view(request):
    """trial balance view."""
    fy,org,context=_filters(request);context['rows']=trial_balance(fy,org);return render(request,'reporting/trial_balance.html',context)
@login_required
def financial_statements(request):
    """financial statements."""
    fy,org,context=_filters(request);context['performance']=statement_of_financial_performance(fy,org);context['position']=statement_of_financial_position(fy,org);return render(request,'reporting/financial_statements.html',context)
@login_required
def mapped_statements(request):
    """mapped statements."""
    fy,org,context=_filters(request);stype=request.GET.get('statement','sfp_perf');context['statement_type']=stype;context['statement_types']=FinancialStatementLine.STATEMENTS;context['rows']=mapped_financial_statement(stype,fy,org);return render(request,'reporting/mapped_statement.html',context)
@login_required
def budget_execution_view(request):
    """budget execution view."""
    fy,org,context=_filters(request);rows,totals=budget_execution(fy,org);context.update({'rows':rows,'totals':totals});return render(request,'reporting/budget_execution.html',context)
@login_required
def budget_actual_view(request):
    """budget actual view."""
    fy,org,context=_filters(request);rows,totals=budget_vs_actual_statutory(fy,org) if fy else ([],{});context.update({'rows':rows,'totals':totals});return render(request,'reporting/budget_actual.html',context)
@login_required
def treasury_view(request):
    """treasury view."""
    _,_,context=_filters(request);rows,total=treasury_cash_position();context.update({'rows':rows,'total':total});return render(request,'reporting/treasury.html',context)
@login_required
def revenue_view(request):
    """revenue view."""
    fy,org,context=_filters(request);context['summary']=revenue_summary(fy,org);return render(request,'reporting/revenue.html',context)
@login_required
def payroll_view(request):
    """payroll view."""
    fy,org,context=_filters(request);context['summary']=payroll_summary(fy,org);return render(request,'reporting/payroll.html',context)
@login_required
def assets_view(request):
    """assets view."""
    _,org,context=_filters(request);context['summary']=asset_summary(org);return render(request,'reporting/assets.html',context)
@login_required
def projects_view(request):
    """projects view."""
    _,org,context=_filters(request);context['summary']=project_summary(org);return render(request,'reporting/projects.html',context)
@login_required
def debt_view(request):
    """debt view."""
    _,_,context=_filters(request);context['summary']=debt_summary();return render(request,'reporting/debt.html',context)
@login_required
def advances_view(request):
    """advances view."""
    _,org,context=_filters(request);context['summary']=advances_summary(org);return render(request,'reporting/advances.html',context)

@login_required
def consolidation_groups(request):
    """consolidation groups."""
    guard=_central(request)
    if guard:return guard
    return render(request,'reporting/consolidation_groups.html',{'items':ConsolidationGroup.objects.prefetch_related('organizations')})
@login_required
def consolidation_group_create(request):
    """consolidation group create."""
    guard=_central(request)
    if guard:return guard
    form=ConsolidationGroupForm(request.POST or None)
    if form.is_valid(): form.save();messages.success(request,'Consolidation group saved.');return redirect('reporting:consolidation_groups')
    return render(request,'reporting/simple_form.html',{'form':form,'title':'Consolidation Group'})
@login_required
def consolidation_runs(request):
    """consolidation runs."""
    guard=_central(request)
    if guard:return guard
    return render(request,'reporting/consolidation_runs.html',{'items':ConsolidationRun.objects.select_related('group','fiscal_year','period','prepared_by')})
@login_required
def consolidation_run_create(request):
    """consolidation run create."""
    guard=_central(request)
    if guard:return guard
    form=ConsolidationRunForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False);item.reference=next_reference('CON',fiscal_year=item.fiscal_year);item.prepared_by=request.user;item.save();messages.success(request,f'Consolidation {item.reference} created.');return redirect('reporting:consolidation_detail',pk=item.pk)
    return render(request,'reporting/simple_form.html',{'form':form,'title':'New Consolidation Run'})
@login_required
def consolidation_detail(request,pk):
    """consolidation detail."""
    guard=_central(request)
    if guard:return guard
    item=get_object_or_404(ConsolidationRun,pk=pk);rows=consolidated_trial_balance(item) if item.status!='draft' else []
    return render(request,'reporting/consolidation_detail.html',{'item':item,'rows':rows,'certification':getattr(item,'certification',None)})
@login_required
def consolidation_prepare(request,pk):
    """consolidation prepare."""
    guard=_central(request)
    if guard:return guard
    item=get_object_or_404(ConsolidationRun,pk=pk)
    if request.method=='POST':
        try:prepare_consolidation(item,request.user);messages.success(request,'Consolidation prepared and matched inter-entity balances eliminated where possible.')
        except Exception as e:messages.error(request,str(e))
    return redirect('reporting:consolidation_detail',pk=pk)
@login_required
def adjustment_create(request,pk):
    """adjustment create."""
    guard=_central(request)
    if guard:return guard
    run=get_object_or_404(ConsolidationRun,pk=pk);form=ConsolidationAdjustmentForm(request.POST or None)
    if form.is_valid():
        x=form.save(commit=False);x.run=run;x.created_by=request.user;x.full_clean();x.save();messages.success(request,'Consolidation adjustment saved.');return redirect('reporting:consolidation_detail',pk=pk)
    return render(request,'reporting/simple_form.html',{'form':form,'title':'Consolidation Adjustment'})
@login_required
def consolidation_statement(request,pk):
    """consolidation statement."""
    guard=_central(request)
    if guard:return guard
    run=get_object_or_404(ConsolidationRun,pk=pk);stype=request.GET.get('statement','sfp_perf');return render(request,'reporting/consolidated_statement.html',{'item':run,'rows':consolidated_financial_statement(run,stype),'statement_type':stype,'statement_types':FinancialStatementLine.STATEMENTS})
@login_required
def inter_entity_register(request):
    """inter entity register."""
    guard=_central(request)
    if guard:return guard
    fy=FiscalYear.objects.filter(pk=request.GET.get('fiscal_year')).first() if request.GET.get('fiscal_year') else FiscalYear.objects.filter(is_current=True).first()
    if request.method=='POST' and fy:
        detect_inter_entity_transactions(fy);auto_match_inter_entity(fy);messages.success(request,'Inter-entity detection and matching completed.')
    qs=InterEntityTransaction.objects.select_related('source_organization','counterparty_organization','source_account','period')
    if fy:qs=qs.filter(fiscal_year=fy)
    return render(request,'reporting/inter_entity.html',{'items':qs,'fiscal_years':FiscalYear.objects.all(),'selected_fy':fy})
@login_required
def certification_edit(request,pk):
    """certification edit."""
    guard=_central(request)
    if guard:return guard
    run=get_object_or_404(ConsolidationRun,pk=pk);cert,_=ConsolidationCertification.objects.get_or_create(run=run)
    form=ConsolidationCertificationForm(request.POST or None,instance=cert)
    if form.is_valid():
        cert=form.save(commit=False)
        if cert.ready:cert.certified_by=request.user;cert.certified_at=timezone.now()
        cert.save();messages.success(request,'Consolidation certification checklist saved.');return redirect('reporting:consolidation_detail',pk=pk)
    return render(request,'reporting/simple_form.html',{'form':form,'title':'Consolidation Certification'})


@login_required
def consolidation_review(request,pk):
    """consolidation review."""
    guard=_central(request)
    if guard:return guard
    run=get_object_or_404(ConsolidationRun,pk=pk)
    if request.method=='POST':
        try:review_consolidation(run,request.user);messages.success(request,'Consolidation independently reviewed.')
        except Exception as e:messages.error(request,str(e))
    return redirect('reporting:consolidation_detail',pk=pk)

@login_required
def consolidation_approve(request,pk):
    """consolidation approve."""
    guard=_central(request)
    if guard:return guard
    run=get_object_or_404(ConsolidationRun,pk=pk)
    if request.method=='POST':
        try:approve_consolidation(run,request.user);messages.success(request,'Consolidated Government accounts approved.')
        except Exception as e:messages.error(request,str(e))
    return redirect('reporting:consolidation_detail',pk=pk)
