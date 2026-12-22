"""Module: forms."""
from django import forms
from .models import Customer,ReceivableInvoice,ReceivableReceipt,ReceiptAllocation,ARCreditNote,BadDebtWriteOff

class CustomerForm(forms.ModelForm):
    """Class: Meta."""
    """Class: CustomerForm."""
    class Meta: model=Customer; fields="__all__"
class ReceivableInvoiceForm(forms.ModelForm):
    """Class: ReceivableInvoiceForm."""
    class Meta:
        """Class: Meta."""
        model=ReceivableInvoice
        exclude=["reference","amount_paid","status","created_by","approved_by","recognition_journal","created_at","approved_at"]
class ReceivableReceiptForm(forms.ModelForm):
    """Class: ReceivableReceiptForm."""
    class Meta:
        """Class: Meta."""
        model=ReceivableReceipt
        exclude=["reference","organization","received_by","settlement_journal","created_at"]
class ReceiptAllocationForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ReceiptAllocationForm."""
    class Meta: model=ReceiptAllocation; fields=["invoice","amount"]
class ARCreditNoteForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ARCreditNoteForm."""
    class Meta: model=ARCreditNote; exclude=["reference","organization","status","created_by","journal"]
class BadDebtWriteOffForm(forms.ModelForm):
    """Class: Meta."""
    """Class: BadDebtWriteOffForm."""
    class Meta: model=BadDebtWriteOff; exclude=["reference","organization","status","approved_by"]
