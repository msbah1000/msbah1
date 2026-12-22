"""Module: admin.
"""
from django.contrib import admin
from .models import *

class RequisitionItemInline(admin.TabularInline):
    """RequisitionItemInline."""
    model = PurchaseRequisitionItem
    extra = 1

@admin.register(PurchaseRequisition)
class PurchaseRequisitionAdmin(admin.ModelAdmin):
    """PurchaseRequisitionAdmin."""
    list_display = ("reference","organization","total_amount","status","requested_by")
    inlines = [RequisitionItemInline]

class POItemInline(admin.TabularInline):
    """POItemInline."""
    model = PurchaseOrderItem
    extra = 1

@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    """PurchaseOrderAdmin."""
    list_display = ("reference","supplier","organization","total_amount","status")
    inlines = [POItemInline]

admin.site.register(Supplier)
admin.site.register(GoodsReceipt)
admin.site.register(GoodsReceiptItem)
