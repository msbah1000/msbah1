"""Module: views.
"""
from core.tenancy import tenant_model, is_system_admin


def _can_manage_procurement(user):
    return bool(getattr(user, 'is_staff', False) or is_system_admin(user))
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from .forms import (
    SupplierForm, PurchaseRequisitionForm, RequisitionItemFormSet,
    PurchaseOrderForm, GoodsReceiptForm, GoodsReceiptItemFormSet
)
from .models import Supplier, PurchaseRequisition, PurchaseOrder, GoodsReceipt
from .services import (
    _seq, recalc_requisition_total, submit_requisition, approve_requisition,
    create_po_from_requisition, confirm_goods_receipt
)

@login_required
def dashboard(request):
    """dashboard."""
    return render(request, "procurement/dashboard.html", {
        "suppliers": Supplier.objects.filter(status="active").count(),
        "requisitions": tenant_model(PurchaseRequisition, request.user, organization_field="organization").count(),
        "pending": tenant_model(PurchaseRequisition, request.user, organization_field="organization").filter(status="submitted").count(),
        "pos": tenant_model(PurchaseOrder, request.user, organization_field="organization").count(),
        "receipts": tenant_model(GoodsReceipt, request.user, organization_field="purchase_order__organization").count(),
        "recent": tenant_model(PurchaseRequisition, request.user, organization_field="organization").select_related("organization")[:8],
    })

@login_required
def supplier_list(request):
    """supplier list."""
    return render(request, "procurement/supplier_list.html", {"items":Supplier.objects.all()})

@login_required
def supplier_create(request):
    """supplier create."""
    form = SupplierForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Supplier created.")
        return redirect("procurement:supplier_list")
    return render(request, "procurement/simple_form.html", {"form":form,"title":"New Supplier"})

@login_required
def requisition_list(request):
    """requisition list."""
    return render(request, "procurement/requisition_list.html", {
        "items":tenant_model(PurchaseRequisition, request.user, organization_field="organization").select_related("organization","commitment")
    })

@login_required
def requisition_create(request):
    """requisition create."""
    if request.method == "POST":
        form = PurchaseRequisitionForm(request.POST)
        if form.is_valid():
            req = form.save(commit=False)
            req.reference = _seq("PR", req.fiscal_year)
            req.requested_by = request.user
            formset = RequisitionItemFormSet(request.POST, instance=req)
            if formset.is_valid():
                req.save()
                formset.save()
                recalc_requisition_total(req)
                messages.success(request, f"Requisition {req.reference} created.")
                return redirect("procurement:requisition_detail", pk=req.pk)
        else:
            formset = RequisitionItemFormSet(request.POST)
    else:
        form = PurchaseRequisitionForm()
        formset = RequisitionItemFormSet()
    return render(request, "procurement/requisition_form.html", {"form":form,"formset":formset})

@login_required
def requisition_detail(request, pk):
    """requisition detail."""
    req = get_object_or_404(tenant_model(PurchaseRequisition, request.user, organization_field="organization").select_related("organization","fiscal_year","budget_line","commitment"), pk=pk)
    return render(request, "procurement/requisition_detail.html", {"item":req})

@login_required
def requisition_submit(request, pk):
    """requisition submit."""
    req = get_object_or_404(tenant_model(PurchaseRequisition, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        if req.requested_by_id != request.user.id and not _can_manage_procurement(request.user):
            messages.error(request, "Only the requester or an authorized manager can submit this requisition.")
            return redirect("procurement:requisition_detail", pk=pk)
        try:
            submit_requisition(req, request.user)
            messages.success(request, "Requisition submitted.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("procurement:requisition_detail", pk=pk)

@login_required
def requisition_approve(request, pk):
    """requisition approve."""
    req = get_object_or_404(tenant_model(PurchaseRequisition, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        if not _can_manage_procurement(request.user):
            messages.error(request, "You do not have permission to approve requisitions.")
            return redirect("procurement:requisition_detail", pk=pk)
        try:
            approve_requisition(req, request.user)
            messages.success(request, "Requisition approved and commitment reserved.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("procurement:requisition_detail", pk=pk)

@login_required
def po_create(request, pk):
    """po create."""
    req = get_object_or_404(tenant_model(PurchaseRequisition, request.user, organization_field="organization"), pk=pk)
    if not _can_manage_procurement(request.user):
        messages.error(request, "You do not have permission to create purchase orders.")
        return redirect("procurement:requisition_detail", pk=pk)
    form = PurchaseOrderForm(request.POST or None)
    if form.is_valid():
        try:
            po = create_po_from_requisition(
                req, form.cleaned_data["supplier"], form.cleaned_data["order_date"],
                form.cleaned_data["expected_delivery_date"], form.cleaned_data["terms"], request.user
            )
            messages.success(request, f"Purchase Order {po.reference} issued.")
            return redirect("procurement:po_detail", pk=po.pk)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "procurement/simple_form.html", {"form":form,"title":"Create Purchase Order"})

@login_required
def po_list(request):
    """po list."""
    return render(request, "procurement/po_list.html", {"items":tenant_model(PurchaseOrder, request.user, organization_field="organization").select_related("supplier","organization","commitment")})

@login_required
def po_detail(request, pk):
    """po detail."""
    return render(request, "procurement/po_detail.html", {"item":get_object_or_404(tenant_model(PurchaseOrder, request.user, organization_field="organization"), pk=pk)})

@login_required
def receipt_create(request, pk):
    """receipt create."""
    po = get_object_or_404(tenant_model(PurchaseOrder, request.user, organization_field="organization"), pk=pk)
    if request.method == "POST":
        form = GoodsReceiptForm(request.POST)
        if form.is_valid():
            grn = form.save(commit=False)
            grn.reference = _seq("GRN", po.requisition.fiscal_year)
            grn.purchase_order = po
            grn.received_by = request.user
            formset = GoodsReceiptItemFormSet(request.POST, instance=grn)
            if formset.is_valid():
                grn.save()
                formset.save()
                messages.success(request, f"Goods Receipt {grn.reference} created.")
                return redirect("procurement:receipt_detail", pk=grn.pk)
        else:
            formset = GoodsReceiptItemFormSet(request.POST)
    else:
        form = GoodsReceiptForm()
        formset = GoodsReceiptItemFormSet()
    return render(request, "procurement/receipt_form.html", {"form":form,"formset":formset,"po":po})

@login_required
def receipt_detail(request, pk):
    """receipt detail."""
    return render(request, "procurement/receipt_detail.html", {"item":get_object_or_404(tenant_model(GoodsReceipt, request.user, organization_field="purchase_order__organization"), pk=pk)})

@login_required
def receipt_confirm(request, pk):
    """receipt confirm."""
    grn = get_object_or_404(tenant_model(GoodsReceipt, request.user, organization_field="purchase_order__organization"), pk=pk)
    if request.method == "POST":
        if not _can_manage_procurement(request.user):
            messages.error(request, "You do not have permission to confirm goods receipts.")
            return redirect("procurement:receipt_detail", pk=pk)
        try:
            confirm_goods_receipt(grn, request.user)
            messages.success(request, "Goods receipt confirmed.")
        except Exception as e:
            messages.error(request, str(e))
    return redirect("procurement:receipt_detail", pk=pk)
