"""Module: views.
"""
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404,redirect,render
from core.tenancy import tenant_queryset,restrict_organization_field,is_agd_user
from .forms import JournalEntryForm,JournalLineFormSet,PostingConfigurationForm
from .models import JournalEntry,JournalLine,AccountingPeriod,PostingConfiguration
from .services import submit_journal,approve_journal,post_journal,reverse_journal,trial_balance_queryset,dimensional_balance_queryset,next_journal_reference

def _journals(request):
    """journals."""
    return tenant_queryset(
        JournalEntry.objects.select_related("organization","period","created_by","approved_by","posted_by"),
        request.user,allow_payment_centre_all=True
    )

@login_required
def dashboard(request):
    """dashboard."""
    qs=_journals(request)
    posted=qs.filter(status="posted")
    return render(request,"ledger/dashboard.html",{
        "journal_count":qs.count(),
        "posted_count":posted.count(),
        "draft_count":qs.filter(status="draft").count(),
        "debits":JournalLine.objects.filter(journal__in=posted).aggregate(v=Sum("debit"))["v"] or 0,
        "credits":JournalLine.objects.filter(journal__in=posted).aggregate(v=Sum("credit"))["v"] or 0,
        "recent":qs[:10],
    })

@login_required
def journal_list(request):
    """journal list."""
    return render(request,"ledger/journal_list.html",{"items":_journals(request)})

@login_required
def journal_create(request):
    """journal create."""
    form=JournalEntryForm(request.POST or None)
    restrict_organization_field(form,request.user)
    if request.method=="POST" and form.is_valid():
        journal=form.save(commit=False)
        if not request.user.is_superuser:
            journal.organization=request.user.organization
        journal.reference=next_journal_reference()
        journal.created_by=request.user
        journal.save()
        formset=JournalLineFormSet(request.POST,instance=journal)
        if formset.is_valid():
            formset.save()
            messages.success(request,f"Journal {journal.reference} created.")
            return redirect("ledger:journal_detail",pk=journal.pk)
        journal.delete()
    else:
        formset=JournalLineFormSet()
    return render(request,"ledger/journal_form.html",{"form":form,"formset":formset})

@login_required
def journal_detail(request,pk):
    """journal detail."""
    item=get_object_or_404(_journals(request),pk=pk)
    return render(request,"ledger/journal_detail.html",{"item":item})

@login_required
def journal_submit(request,pk):
    """journal submit."""
    item=get_object_or_404(_journals(request),pk=pk)
    if request.method=="POST":
        try: submit_journal(item,request.user); messages.success(request,"Journal submitted.")
        except Exception as e: messages.error(request,str(e))
    return redirect("ledger:journal_detail",pk=pk)

@login_required
def journal_approve(request,pk):
    """journal approve."""
    item=get_object_or_404(_journals(request),pk=pk)
    if request.method=="POST":
        try: approve_journal(item,request.user); messages.success(request,"Journal approved.")
        except Exception as e: messages.error(request,str(e))
    return redirect("ledger:journal_detail",pk=pk)

@login_required
def journal_post(request,pk):
    """journal post."""
    item=get_object_or_404(_journals(request),pk=pk)
    if request.method=="POST":
        try: post_journal(item,request.user); messages.success(request,"Journal posted to General Ledger.")
        except Exception as e: messages.error(request,str(e))
    return redirect("ledger:journal_detail",pk=pk)

@login_required
def journal_reverse(request,pk):
    """journal reverse."""
    item=get_object_or_404(_journals(request),pk=pk)
    if request.method=="POST":
        try:
            rev=reverse_journal(item,request.user,request.POST.get("reason","Correction"))
            messages.success(request,f"Reversal journal {rev.reference} posted.")
        except Exception as e: messages.error(request,str(e))
    return redirect("ledger:journal_detail",pk=pk)

@login_required
def general_ledger(request):
    """general ledger."""
    account_id=request.GET.get("account")
    lines=JournalLine.objects.filter(journal__status="posted",journal__in=_journals(request)).select_related("journal","account")
    if account_id: lines=lines.filter(account_id=account_id)
    return render(request,"ledger/general_ledger.html",{"items":lines.order_by("journal__date","journal__id","id")})

@login_required
def trial_balance(request):
    """trial balance."""
    org=None if (request.user.is_superuser or is_agd_user(request.user)) else request.user.organization
    rows=[]
    total_debit=Decimal("0"); total_credit=Decimal("0")
    for r in trial_balance_queryset(organization=org):
        r["balance"]=(r["debit_total"] or 0)-(r["credit_total"] or 0)
        total_debit+=r["debit_total"] or 0; total_credit+=r["credit_total"] or 0
        rows.append(r)
    return render(request,"ledger/trial_balance.html",{
        "items":rows,"total_debit":total_debit,"total_credit":total_credit,
        "consolidated":org is None
    })

@login_required
def period_list(request):
    """period list."""
    return render(request,"ledger/period_list.html",{"items":AccountingPeriod.objects.select_related("fiscal_year")})

@login_required
def posting_configuration(request):
    """posting configuration."""
    items=PostingConfiguration.objects.select_related(
        "organization","accounts_payable_account","accounts_receivable_account","default_bank_account"
    )
    return render(request,"ledger/posting_configuration.html",{"items":items})


@login_required
def dimensional_report(request):
    """dimensional report."""
    allowed=[
        ("fund","Fund"),("programme","Programme"),("project","Project"),
        ("function","Function"),("economic","Economic Classification"),
        ("funding_source","Funding Source"),("location","Location"),
        ("cost_centre","Cost Centre"),("counterparty","Counterparty"),
    ]
    selected=request.GET.get("dimension","fund")
    if selected not in dict(allowed):
        selected="fund"
    org=None if (request.user.is_superuser or is_agd_user(request.user)) else request.user.organization
    rows=[]
    for row in dimensional_balance_queryset(organization=org,dimension=selected):
        row["balance"]=(row["debit_total"] or 0)-(row["credit_total"] or 0)
        rows.append(row)
    return render(request,"ledger/dimensional_report.html",{
        "items":rows,"dimension_types":allowed,"selected":selected,
        "dimension_label":dict(allowed)[selected],
        "consolidated":org is None,
    })
