"""Module: views.
"""
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404,redirect,render
from django.utils import timezone
from core.tenancy import tenant_queryset,tenant_get_object_or_404,restrict_organization_field,is_agd_user
from .models import Customer,ReceivableInvoice,ReceivableReceipt
from .forms import CustomerForm,ReceivableInvoiceForm,ReceivableReceiptForm
from .services import _seq,approve_receivable_invoice,allocate_receipt

def _invoices(request):
    """invoices."""
    return tenant_queryset(
        ReceivableInvoice.objects.select_related("organization","customer","revenue_account","recognition_journal"),
        request.user
    )
def _receipts(request):
    """receipts."""
    return tenant_queryset(
        ReceivableReceipt.objects.select_related("organization","customer","settlement_journal"),
        request.user
    )

@login_required
def dashboard(request):
    """dashboard."""
    qs=_invoices(request)
    outstanding=sum((x.outstanding_amount for x in qs.exclude(status__in=["paid","cancelled","written_off"])),Decimal("0"))
    return render(request,"receivables/dashboard.html",{
        "invoice_count":qs.count(),
        "outstanding":outstanding,
        "overdue":sum(1 for x in qs.exclude(status__in=["paid","cancelled","written_off"]) if x.due_date<timezone.localdate()),
        "receipt_count":_receipts(request).count(),
        "recent":qs[:8],
    })

@login_required
def customer_list(request):
    """customer list."""
    return render(request,"receivables/customer_list.html",{"items":Customer.objects.filter(active=True)})

@login_required
def customer_create(request):
    """customer create."""
    form=CustomerForm(request.POST or None)
    if form.is_valid():
        form.save(); messages.success(request,"Customer/debtor saved."); return redirect("receivables:customer_list")
    return render(request,"receivables/simple_form.html",{"form":form,"title":"Customer / Debtor"})

@login_required
def invoice_list(request):
    """invoice list."""
    return render(request,"receivables/invoice_list.html",{"items":_invoices(request)})

@login_required
def invoice_create(request):
    """invoice create."""
    form=ReceivableInvoiceForm(request.POST or None)
    restrict_organization_field(form,request.user)
    if form.is_valid():
        item=form.save(commit=False)
        item.organization=request.user.organization
        item.created_by=request.user
        item.reference=_seq("ARI",ReceivableInvoice)
        try:
            item.full_clean();item.save()
            messages.success(request,f"Receivable {item.reference} created.")
            return redirect("receivables:invoice_detail",pk=item.pk)
        except Exception as e: form.add_error(None,str(e))
    return render(request,"receivables/simple_form.html",{"form":form,"title":"New Receivable Invoice"})

@login_required
def invoice_detail(request,pk):
    """invoice detail."""
    item=tenant_get_object_or_404(ReceivableInvoice.objects.all(),request.user,pk=pk)
    return render(request,"receivables/invoice_detail.html",{"item":item})

@login_required
def invoice_approve(request,pk):
    """invoice approve."""
    item=tenant_get_object_or_404(ReceivableInvoice.objects.all(),request.user,pk=pk)
    if request.method=="POST":
        try: approve_receivable_invoice(item,request.user);messages.success(request,"Receivable approved and posted to GL.")
        except Exception as e: messages.error(request,str(e))
    return redirect("receivables:invoice_detail",pk=pk)

@login_required
def receipt_list(request):
    """receipt list."""
    return render(request,"receivables/receipt_list.html",{"items":_receipts(request)})

@login_required
def receipt_create(request):
    """receipt create."""
    form=ReceivableReceiptForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False)
        item.organization=request.user.organization
        item.received_by=request.user
        item.reference=_seq("ARR",ReceivableReceipt)
        try:
            item.full_clean();item.save()
            messages.success(request,f"Receipt {item.reference} created. Allocate it to invoices.")
            return redirect("receivables:receipt_allocate",pk=item.pk)
        except Exception as e: form.add_error(None,str(e))
    return render(request,"receivables/simple_form.html",{"form":form,"title":"Receive Customer Payment"})

@login_required
def receipt_allocate(request,pk):
    """receipt allocate."""
    receipt=tenant_get_object_or_404(ReceivableReceipt.objects.all(),request.user,pk=pk)
    invoices=_invoices(request).filter(customer=receipt.customer).exclude(status__in=["paid","cancelled","written_off"])
    if request.method=="POST":
        from .models import ReceiptAllocation
        allocations=[]
        for inv in invoices:
            raw=request.POST.get(f"invoice_{inv.pk}","0") or "0"
            amount=Decimal(raw)
            if amount>0:
                allocations.append(ReceiptAllocation(receipt=receipt,invoice=inv,amount=amount))
        try:
            allocate_receipt(receipt,allocations,request.user)
            messages.success(request,"Receipt allocated and posted to GL.")
            return redirect("receivables:receipt_list")
        except Exception as e: messages.error(request,str(e))
    return render(request,"receivables/receipt_allocate.html",{"receipt":receipt,"invoices":invoices})

@login_required
def ageing(request):
    """ageing."""
    today=timezone.localdate()
    items=[]
    totals={"current":Decimal("0"),"d31":Decimal("0"),"d61":Decimal("0"),"d91":Decimal("0")}
    for inv in _invoices(request).exclude(status__in=["paid","cancelled","written_off"]):
        days=max((today-inv.due_date).days,0)
        amount=inv.outstanding_amount
        bucket="current" if days<=30 else "d31" if days<=60 else "d61" if days<=90 else "d91"
        totals[bucket]+=amount
        items.append({"invoice":inv,"days":days,"amount":amount})
    return render(request,"receivables/ageing.html",{"items":items,"totals":totals})

@login_required
def customer_statement(request,customer_id):
    """customer statement."""
    customer=get_object_or_404(Customer,pk=customer_id)
    items=_invoices(request).filter(customer=customer).order_by("invoice_date","id")
    return render(request,"receivables/customer_statement.html",{"customer":customer,"items":items})
