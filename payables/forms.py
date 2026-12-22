"""Module: forms.
"""
from django import forms
from .models import SupplierInvoice, PaymentVoucher

class SupplierInvoiceForm(forms.ModelForm):
    """SupplierInvoiceForm."""
    class Meta:
        """Meta."""
        model = SupplierInvoice
        fields = [
            "supplier","supplier_invoice_number","invoice_date","purchase_order",
            "organization","gross_amount","tax_amount","retention_amount","other_deductions"
        ]

class PaymentVoucherForm(forms.ModelForm):
    """PaymentVoucherForm."""
    class Meta:
        """Meta."""
        model = PaymentVoucher
        fields = ["payment_method"]
