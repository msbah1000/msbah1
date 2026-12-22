"""Module: services.
"""
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from audit.models import AuditLog
from ledger.services import create_source_journal,get_posting_configuration
from .models import ReceivableInvoice,ReceivableReceipt,ReceiptAllocation

def _seq(prefix, model=None):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix)

@transaction.atomic
def approve_receivable_invoice(invoice,user):
    """approve receivable invoice."""
    invoice = ReceivableInvoice.objects.select_for_update().select_related("organization","customer","revenue_account").get(pk=invoice.pk)
    if invoice.status == "approved":
        return invoice.recognition_journal
    if invoice.status not in {"draft", "submitted"}:
        raise ValueError("Only draft/submitted receivable invoices can be approved.")
    if invoice.created_by_id==user.id and not getattr(user, "is_superuser", False):
        raise ValueError("Segregation of duties: receivable creator cannot approve the same invoice.")
    invoice.full_clean()
    cfg=get_posting_configuration(invoice.organization)

    lines=[
        {
            "account":cfg.accounts_receivable_account,
            "description":f"Receivable {invoice.reference} - {invoice.customer.name}",
            "debit":invoice.total_amount,"credit":Decimal("0.00")
        },
        {
            "account":invoice.revenue_account,
            "description":invoice.description,
            "debit":Decimal("0.00"),"credit":invoice.amount_excluding_tax
        },
    ]
    if invoice.tax_vat_amount:
        if not cfg.output_tax_account:
            raise ValueError("Output tax/VAT account is not configured.")
        lines.append({
            "account":cfg.output_tax_account,
            "description":f"Tax/VAT on {invoice.reference}",
            "debit":Decimal("0.00"),"credit":invoice.tax_vat_amount
        })

    journal=create_source_journal(
        organization=invoice.organization,date=invoice.invoice_date,
        description=f"AR recognition {invoice.reference}",
        source_module="accounts_receivable",
        source_reference=invoice.reference,user=user,lines=lines,auto_post=True
    )
    invoice.recognition_journal=journal
    invoice.approved_by=user
    invoice.approved_at=timezone.now()
    invoice.status="approved"
    invoice.save(update_fields=["recognition_journal","approved_by","approved_at","status"])
    AuditLog.objects.create(
        user=user,action="approve",module="receivables",
        record_reference=invoice.reference,
        description=f"Receivable approved and posted to GL as {journal.reference}."
    )
    return journal

@transaction.atomic
def allocate_receipt(receipt,allocations,user):
    """allocate receipt."""
    receipt = ReceivableReceipt.objects.select_for_update().select_related("organization","customer").get(pk=receipt.pk)
    if receipt.settlement_journal_id:
        return receipt.settlement_journal
    total=sum((a.amount for a in allocations),Decimal("0.00"))
    if total != receipt.amount:
        raise ValueError("Receipt allocations must equal the receipt amount.")
    cfg=get_posting_configuration(receipt.organization)

    for allocation in allocations:
        allocation.receipt=receipt
        allocation.full_clean()
        allocation.save()
        inv=ReceivableInvoice.objects.select_for_update().get(pk=allocation.invoice_id)
        inv.amount_paid += allocation.amount
        inv.status="paid" if inv.amount_paid>=inv.total_amount else "partially_paid"
        inv.save(update_fields=["amount_paid","status"])

    journal=create_source_journal(
        organization=receipt.organization,date=receipt.receipt_date,
        description=f"AR receipt {receipt.reference} - {receipt.customer.name}",
        source_module="accounts_receivable_receipt",
        source_reference=receipt.reference,user=user,
        lines=[
            {
                "account":cfg.default_bank_account,
                "description":receipt.external_reference or receipt.reference,
                "debit":receipt.amount,"credit":Decimal("0.00")
            },
            {
                "account":cfg.accounts_receivable_account,
                "description":f"Settlement {receipt.customer.name}",
                "debit":Decimal("0.00"),"credit":receipt.amount
            }
        ],auto_post=True
    )
    receipt.settlement_journal=journal
    receipt.save(update_fields=["settlement_journal"])
    AuditLog.objects.create(
        user=user,action="post",module="receivables",
        record_reference=receipt.reference,
        description=f"AR receipt allocated and posted as {journal.reference}."
    )
    return journal
