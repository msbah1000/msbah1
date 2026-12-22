"""Module: views.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from core.tenancy import (
    tenant_queryset, tenant_get_object_or_404, ensure_same_tenant,
    is_agd_user, has_group, restrict_organization_field
)
from .forms import SupplierInvoiceForm
from .models import SupplierInvoice, PaymentVoucher
from .services import (
    _seq, run_three_way_match, submit_invoice, approve_invoice,
    create_payment_voucher, submit_voucher,
    mda_approve_1, mda_approve_2, agd_approve_1, agd_approve_2,
    mark_voucher_paid
)

def _invoice_qs(request):
    """invoice qs."""
    # AGD is not given cross-Government invoice access by default; it receives
    # Government-wide access to fully MDA-approved vouchers instead.
    return tenant_queryset(
        SupplierInvoice.objects.select_related("supplier","purchase_order","organization"),
        request.user
    )

def _voucher_qs(request):
    """voucher qs."""
    return tenant_queryset(
        PaymentVoucher.objects.select_related(
            "invoice","organization","budget_line","budget_line__account",
            "prepared_by","mda_approver_1","mda_approver_2",
            "agd_approver_1","agd_approver_2","approved_by","authorized_by"
        ),
        request.user,
        allow_payment_centre_all=True,
    )

@login_required
def dashboard(request):
    """dashboard."""
    invoices = _invoice_qs(request)
    vouchers = _voucher_qs(request)

    # BE 00's actionable queue starts only after both MDA approvals.
    if is_agd_user(request.user) and not request.user.is_superuser:
        actionable = vouchers.filter(status__in=["mda_approved_2","agd_approved_1","authorized"])
    else:
        actionable = vouchers.exclude(status__in=["paid","cancelled","rejected"])

    return render(request, "payables/dashboard.html", {
        "invoice_count": invoices.count(),
        "invoice_exceptions": invoices.filter(status="exception").count(),
        "approved_invoices": invoices.filter(status="approved").count(),
        "voucher_count": vouchers.count(),
        "authorized_vouchers": vouchers.filter(status="authorized").count(),
        "actionable_vouchers": actionable.count(),
        "recent_invoices": invoices[:8],
    })

@login_required
def invoice_list(request):
    """invoice list."""
    return render(request, "payables/invoice_list.html", {"items": _invoice_qs(request)})

@login_required
def invoice_create(request):
    """invoice create."""
    # Creates a new record/document in controlled initial state.
    if is_agd_user(request.user) and not request.user.is_superuser:
        messages.error(request, "AGD (Accountant General's Department) does not originate MDA supplier invoices.")
        return redirect("payables:dashboard")

    form = SupplierInvoiceForm(request.POST or None)
    restrict_organization_field(form, request.user)
    if form.is_valid():
        inv = form.save(commit=False)
        inv.created_by = request.user
        inv.organization = request.user.organization
        ensure_same_tenant(request.user, inv.purchase_order.organization)
        inv.reference = _seq("INV", inv.purchase_order.requisition.fiscal_year)
        try:
            inv.full_clean()
            inv.save()
            messages.success(request, f"Invoice {inv.reference} created.")
            return redirect("payables:invoice_detail", pk=inv.pk)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "payables/simple_form.html", {"form":form,"title":"New Supplier Invoice"})

@login_required
def invoice_detail(request, pk):
    """invoice detail."""
    item = tenant_get_object_or_404(
        SupplierInvoice.objects.select_related("supplier","purchase_order","organization","created_by","approved_by"),
        request.user, pk=pk
    )
    return render(request, "payables/invoice_detail.html", {"item":item})

@login_required
def invoice_match(request, pk):
    """invoice match."""
    # Matching links related records using keys/tolerance rules.
    item = tenant_get_object_or_404(SupplierInvoice.objects.all(), request.user, pk=pk)
    if request.method == "POST":
        result = run_three_way_match(item)
        (messages.success if result.result == "passed" else messages.error)(request, result.message)
    return redirect("payables:invoice_detail", pk=pk)

@login_required
def invoice_submit(request, pk):
    """invoice submit."""
    # Submission moves record into approval workflow after validation checks.
    item = tenant_get_object_or_404(SupplierInvoice.objects.all(), request.user, pk=pk)
    if request.method == "POST":
        try:
            submit_invoice(item, request.user)
            messages.success(request, "Invoice submitted.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("payables:invoice_detail", pk=pk)

@login_required
def invoice_approve(request, pk):
    """invoice approve."""
    # Approval step enforces status/permission/segregation rules before state change.
    item = tenant_get_object_or_404(SupplierInvoice.objects.all(), request.user, pk=pk)
    if request.method == "POST":
        try:
            approve_invoice(item, request.user)
            messages.success(request, "Invoice approved.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("payables:invoice_detail", pk=pk)

@login_required
def voucher_create(request, pk):
    """voucher create."""
    # Creates a new record/document in controlled initial state.
    invoice = tenant_get_object_or_404(SupplierInvoice.objects.all(), request.user, pk=pk)
    if is_agd_user(request.user) and not request.user.is_superuser:
        messages.error(request, "AGD cannot create MDA payment vouchers.")
        return redirect("payables:invoice_detail", pk=pk)
    if request.method != "POST":
        return redirect("payables:invoice_detail", pk=pk)
    try:
        voucher = create_payment_voucher(invoice, request.user)
        messages.success(request, f"Payment voucher {voucher.reference} ready.")
        return redirect("payables:voucher_detail", pk=voucher.pk)
    except Exception as e:
        messages.error(request, str(e))
        return redirect("payables:invoice_detail", pk=pk)

@login_required
def voucher_list(request):
    """voucher list."""
    items = _voucher_qs(request)
    if is_agd_user(request.user) and not request.user.is_superuser:
        # AGD sees Government vouchers only after both MDA approvals.
        items = items.filter(status__in=["mda_approved_2","agd_approved_1","authorized","paid"])
    return render(request, "payables/voucher_list.html", {
        "items": items,
        "agd_view": is_agd_user(request.user),
    })

@login_required
def voucher_detail(request, pk):
    """voucher detail."""
    item = tenant_get_object_or_404(
        PaymentVoucher.objects.select_related(
            "invoice","organization","budget_line","budget_line__account",
            "prepared_by","mda_approver_1","mda_approver_2",
            "agd_approver_1","agd_approver_2","approved_by","authorized_by"
        ),
        request.user,
        allow_payment_centre_all=True,
        pk=pk,
    )
    if is_agd_user(request.user) and not request.user.is_superuser and item.status in {"draft","submitted","mda_approved_1"}:
        messages.error(request, "This voucher has not yet completed both MDA approval stages.")
        return redirect("payables:voucher_list")

    ctx = {
        "item": item,
        "is_agd": is_agd_user(request.user),
        "can_mda_approve_1": (
            item.status == "submitted"
            and not is_agd_user(request.user)
            and has_group(request.user, "MDA Voucher Approver 1")
        ),
        "can_mda_approve_2": (
            item.status == "mda_approved_1"
            and not is_agd_user(request.user)
            and has_group(request.user, "MDA Voucher Approver 2")
        ),
        "can_agd_approve_1": (
            item.status == "mda_approved_2"
            and is_agd_user(request.user)
            and has_group(request.user, "AGD Voucher Approver 1")
        ),
        "can_agd_approve_2": (
            item.status == "agd_approved_1"
            and is_agd_user(request.user)
            and has_group(request.user, "AGD Voucher Approver 2")
        ),
        "can_pay": (
            item.status == "authorized"
            and is_agd_user(request.user)
            and (has_group(request.user, "AGD Payment Officer") or has_group(request.user, "AGD Voucher Approver 2"))
        ),
    }
    return render(request, "payables/voucher_detail.html", ctx)

@login_required
def voucher_submit(request, pk):
    """voucher submit."""
    # Submission moves record into approval workflow after validation checks.
    item = tenant_get_object_or_404(PaymentVoucher.objects.all(), request.user, pk=pk)
    if request.method == "POST":
        try:
            submit_voucher(item, request.user)
            messages.success(request, "Voucher submitted to MDA Approver 1.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("payables:voucher_detail", pk=pk)

@login_required
def voucher_mda_approve_1(request, pk):
    """voucher mda approve 1."""
    # Approval step enforces status/permission/segregation rules before state change.
    item = tenant_get_object_or_404(PaymentVoucher.objects.all(), request.user, pk=pk)
    if request.method == "POST":
        try:
            mda_approve_1(item, request.user)
            messages.success(request, "MDA Approver 1 approval recorded.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("payables:voucher_detail", pk=pk)

@login_required
def voucher_mda_approve_2(request, pk):
    """voucher mda approve 2."""
    # Approval step enforces status/permission/segregation rules before state change.
    item = tenant_get_object_or_404(PaymentVoucher.objects.all(), request.user, pk=pk)
    if request.method == "POST":
        try:
            mda_approve_2(item, request.user)
            messages.success(request, "MDA Approver 2 approval recorded. Voucher sent to AGD (Accountant General's Department).")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("payables:voucher_detail", pk=pk)

@login_required
def voucher_agd_approve_1(request, pk):
    """voucher agd approve 1."""
    # Approval step enforces status/permission/segregation rules before state change.
    item = tenant_get_object_or_404(PaymentVoucher.objects.all(), request.user, allow_payment_centre_all=True, pk=pk)
    if request.method == "POST":
        try:
            agd_approve_1(item, request.user)
            messages.success(request, "AGD Approver 1 approval recorded.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("payables:voucher_detail", pk=pk)

@login_required
def voucher_agd_approve_2(request, pk):
    """voucher agd approve 2."""
    # Approval step enforces status/permission/segregation rules before state change.
    item = tenant_get_object_or_404(PaymentVoucher.objects.all(), request.user, allow_payment_centre_all=True, pk=pk)
    if request.method == "POST":
        try:
            agd_approve_2(item, request.user)
            messages.success(request, "AGD Approver 2 approved and authorized the Government payment.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("payables:voucher_detail", pk=pk)

# Backward-compatible aliases.
voucher_approve = voucher_mda_approve_1
voucher_authorize = voucher_agd_approve_2

@login_required
def voucher_pay(request, pk):
    """voucher pay."""
    item = tenant_get_object_or_404(PaymentVoucher.objects.all(), request.user, allow_payment_centre_all=True, pk=pk)
    if request.method == "POST":
        payment_reference = request.POST.get("payment_reference","").strip()
        if not payment_reference:
            messages.error(request, "Payment reference is required.")
        else:
            try:
                mark_voucher_paid(item, request.user, payment_reference)
                messages.success(request, "Government payment recorded by AGD.")
            except Exception as e:
                messages.error(request, str(e))
    return redirect("payables:voucher_detail", pk=pk)


@login_required
def ageing(request):
    """ageing."""
    from django.utils import timezone
    from decimal import Decimal
    today=timezone.localdate()
    items=[]
    totals={"current":Decimal("0"),"d31":Decimal("0"),"d61":Decimal("0"),"d91":Decimal("0")}
    for inv in _invoice_qs(request).filter(status__in=["approved"]):
        due=inv.due_date or inv.invoice_date
        days=max((today-due).days,0)
        amount=inv.gross_amount+inv.tax_amount
        bucket="current" if days<=30 else "d31" if days<=60 else "d61" if days<=90 else "d91"
        totals[bucket]+=amount
        items.append({"invoice":inv,"days":days,"amount":amount,"bucket":bucket})
    return render(request,"payables/ageing.html",{"items":items,"totals":totals})

@login_required
def supplier_statement(request, supplier_id):
    """supplier statement."""
    qs=_invoice_qs(request).filter(supplier_id=supplier_id).order_by("invoice_date","id")
    supplier=qs.first().supplier if qs.exists() else None
    return render(request,"payables/supplier_statement.html",{"items":qs,"supplier":supplier})
