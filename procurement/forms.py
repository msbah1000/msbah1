"""Module: forms.
"""
from django import forms
from django.forms import inlineformset_factory
from .models import (
    Supplier, PurchaseRequisition, PurchaseRequisitionItem,
    PurchaseOrder, PurchaseOrderItem, GoodsReceipt, GoodsReceiptItem
)

class SupplierForm(forms.ModelForm):
    """SupplierForm."""
    class Meta:
        """Meta."""
        model = Supplier
        fields = "__all__"

class PurchaseRequisitionForm(forms.ModelForm):
    """PurchaseRequisitionForm."""
    class Meta:
        """Meta."""
        model = PurchaseRequisition
        fields = ["organization","fiscal_year","budget_line","purpose"]

RequisitionItemFormSet = inlineformset_factory(
    PurchaseRequisition, PurchaseRequisitionItem,
    fields=["description","quantity","unit","estimated_unit_price"],
    extra=2, can_delete=True
)

class PurchaseOrderForm(forms.ModelForm):
    """PurchaseOrderForm."""
    class Meta:
        """Meta."""
        model = PurchaseOrder
        fields = ["supplier","order_date","expected_delivery_date","terms"]

class GoodsReceiptForm(forms.ModelForm):
    """GoodsReceiptForm."""
    class Meta:
        """Meta."""
        model = GoodsReceipt
        fields = ["delivery_note","received_date","remarks"]

GoodsReceiptItemFormSet = inlineformset_factory(
    GoodsReceipt, GoodsReceiptItem,
    fields=["po_item","quantity_received","accepted_quantity","rejected_quantity","remarks"],
    extra=1, can_delete=True
)
