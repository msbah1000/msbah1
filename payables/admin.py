"""Module: admin.
"""
from django.contrib import admin
from .models import SupplierInvoice, InvoiceMatchResult, PaymentVoucher, PaymentDeduction

@admin.register(SupplierInvoice)
class SupplierInvoiceAdmin(admin.ModelAdmin):
    """SupplierInvoiceAdmin."""
    list_display = ("reference","supplier","supplier_invoice_number","gross_amount","status","invoice_date")
    list_filter = ("status","supplier")
    search_fields = ("reference","supplier_invoice_number","supplier__legal_name")

@admin.register(PaymentVoucher)
class PaymentVoucherAdmin(admin.ModelAdmin):
    """PaymentVoucherAdmin."""
    list_display = ("reference","payee_name","gross_amount","net_amount","status","created_at")
    list_filter = ("status","payment_method")

admin.site.register(InvoiceMatchResult)
admin.site.register(PaymentDeduction)
