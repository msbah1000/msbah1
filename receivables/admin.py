"""Module: admin.
"""
from django.contrib import admin
from .models import *
for m in [Customer,ReceivableInvoice,ReceivableReceipt,ReceiptAllocation,ARCreditNote,BadDebtWriteOff]:
    admin.site.register(m)
