"""Module: monitoring.
"""
from decimal import Decimal
from django.db.models import Count, Q
from django.utils import timezone

from .models import ControlException, ControlRule
from .services import create_control_exception


def ensure_exception(*, code, organization, module, transaction_type,
                     transaction_reference, severity, title, description):
    """ensure exception."""
    existing = ControlException.objects.filter(
        rule__code=code,
        transaction_reference=transaction_reference,
        status__in=["open", "investigating"],
    ).first()
    if existing:
        return existing, False

    obj = create_control_exception(
        rule_code=code,
        organization=organization,
        module=module,
        transaction_type=transaction_type,
        transaction_reference=transaction_reference,
        severity=severity,
        title=title,
        description=description,
    )
    return obj, True


def scan_duplicate_supplier_invoices():
    """scan duplicate supplier invoices."""
    from payables.models import SupplierInvoice

    created = 0
    duplicates = (
        SupplierInvoice.objects
        .values("supplier_id", "supplier_invoice_number")
        .annotate(n=Count("id"))
        .filter(n__gt=1)
    )
    for row in duplicates:
        invoices = SupplierInvoice.objects.filter(
            supplier_id=row["supplier_id"],
            supplier_invoice_number=row["supplier_invoice_number"],
        ).select_related("organization", "supplier")
        for invoice in invoices:
            _, was_created = ensure_exception(
                code="CTRL-DUPINV-01",
                organization=invoice.organization,
                module="payables",
                transaction_type="supplier_invoice",
                transaction_reference=invoice.reference,
                severity="exception",
                title="Possible duplicate supplier invoice",
                description=(
                    f"Supplier invoice number {invoice.supplier_invoice_number} "
                    f"appears more than once for supplier {invoice.supplier}."
                ),
            )
            created += int(was_created)
    return created


def scan_unreconciled_bank_transactions():
    """scan unreconciled bank transactions."""
    from treasury.models import BankStatementLine

    created = 0
    qs = BankStatementLine.objects.filter(
        matched=False,
        statement__status__in=["imported", "validated"],
    ).select_related("statement__bank_account__organization")

    for line in qs:
        org = line.statement.bank_account.organization
        _, was_created = ensure_exception(
            code="CTRL-BANKREC-01",
            organization=org,
            module="treasury",
            transaction_type="bank_reconciliation",
            transaction_reference=f"{line.statement.reference}:{line.pk}",
            severity="exception",
            title="Unmatched bank transaction",
            description=(
                f"{line.transaction_date}: {line.description}; "
                f"debit={line.debit}, credit={line.credit}."
            ),
        )
        created += int(was_created)
    return created


def scan_stale_released_payments(days=3):
    """scan stale released payments."""
    from treasury.models import PaymentBatchItem

    cutoff = timezone.now() - timezone.timedelta(days=days)
    created = 0
    qs = PaymentBatchItem.objects.filter(
        status="released",
        batch__released_at__lt=cutoff,
    ).select_related("batch__bank_account__organization", "voucher")

    for item in qs:
        org = item.batch.bank_account.organization
        _, was_created = ensure_exception(
            code="CTRL-PAYSETTLE-01",
            organization=org,
            module="treasury",
            transaction_type="payment_settlement",
            transaction_reference=item.voucher.reference,
            severity="warning",
            title="Released payment awaiting bank confirmation",
            description=(
                f"Voucher {item.voucher.reference} was released more than "
                f"{days} day(s) ago and is not confirmed paid."
            ),
        )
        created += int(was_created)
    return created


def run_control_scan():
    """run control scan."""
    results = {
        "duplicate_supplier_invoices": scan_duplicate_supplier_invoices(),
        "unreconciled_bank_transactions": scan_unreconciled_bank_transactions(),
        "stale_released_payments": scan_stale_released_payments(),
    }
    results["total_created"] = sum(results.values())
    return results
