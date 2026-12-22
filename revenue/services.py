"""Module: services.
"""
from decimal import Decimal
import secrets
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from audit.models import AuditLog
from ledger.models import JournalEntry, JournalLine, AccountingPeriod
from ledger.services import create_source_journal, get_posting_configuration
from .models import RevenueReceipt

def _seq(prefix, fiscal_year=None):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix, fiscal_year=fiscal_year)


@transaction.atomic
def issue_assessment(assessment, user):
    """issue assessment."""
    assessment = type(assessment).objects.select_for_update().select_related("organization","payer","revenue_source__category__revenue_account").get(pk=assessment.pk)
    if assessment.status == "issued":
        return assessment.recognition_journal
    if assessment.status != "draft":
        raise ValueError("Only draft assessments can be issued.")
    cfg = get_posting_configuration(assessment.organization)
    journal = create_source_journal(
        organization=assessment.organization,
        date=assessment.assessment_date,
        description=f"Revenue/AR assessment {assessment.reference}",
        source_module="revenue_assessment",
        source_reference=assessment.reference,
        user=user,
        lines=[
            {
                "account": cfg.accounts_receivable_account,
                "description": f"Receivable from {assessment.payer.name}",
                "debit": assessment.amount_due, "credit": Decimal("0.00")
            },
            {
                "account": assessment.revenue_source.category.revenue_account,
                "description": assessment.description,
                "debit": Decimal("0.00"), "credit": assessment.amount_due
            },
        ],
        auto_post=True,
    )
    assessment.status = "issued"
    assessment.recognition_journal = journal
    assessment.save(update_fields=["status","recognition_journal"])
    AuditLog.objects.create(
        user=user, action="post", module="revenue",
        record_reference=assessment.reference,
        description=f"Revenue assessment issued and posted to AR/GL as {journal.reference}."
    )
    return journal

@transaction.atomic
def record_collection(collection, user):
    """record collection."""
    assessment = type(collection.assessment).objects.select_for_update().select_related("payer","fiscal_year").get(pk=collection.assessment_id)
    collection.assessment = assessment
    if collection.pk:
        existing = RevenueReceipt.objects.filter(collection_id=collection.pk).order_by("-id").first()
        if existing:
            return existing
    if collection.amount > assessment.outstanding_amount:
        raise ValueError("Collection exceeds outstanding assessment.")
    collection.save()
    assessment.amount_paid += collection.amount
    assessment.status = "paid" if assessment.amount_paid >= assessment.amount_due else "partially_paid"
    assessment.save(update_fields=["amount_paid","status"])

    receipt = RevenueReceipt.objects.create(
        receipt_number=_seq("RECPT", assessment.fiscal_year),
        collection=collection,
        payer_name=assessment.payer.name,
        revenue_description=assessment.description,
        amount=collection.amount,
        verification_code=secrets.token_hex(16),
    )

    AuditLog.objects.create(
        user=user, action="create", module="revenue",
        record_reference=collection.reference,
        description=f"Revenue collection recorded and receipt {receipt.receipt_number} issued."
    )
    return receipt

def recalc_deposit_total(deposit):
    """recalc deposit total."""
    total = deposit.items.aggregate(v=Sum("amount"))["v"] or Decimal("0.00")
    deposit.amount = total
    deposit.save(update_fields=["amount"])
    return total

@transaction.atomic
def confirm_deposit(deposit, user):
    """confirm deposit."""
    deposit = type(deposit).objects.select_for_update().select_related("bank_account").get(pk=deposit.pk)
    if deposit.status == "deposited":
        return deposit
    total = recalc_deposit_total(deposit)
    if total <= 0:
        raise ValueError("Deposit has no collections.")
    account = type(deposit.bank_account).objects.select_for_update().get(pk=deposit.bank_account_id)
    deposit.status = "deposited"
    deposit.save(update_fields=["status"])
    account.current_balance += total
    account.save(update_fields=["current_balance"])
    AuditLog.objects.create(
        user=user, action="approve", module="revenue",
        record_reference=deposit.reference,
        description=f"Revenue deposit confirmed for D{total}."
    )
    return deposit

@transaction.atomic
def post_collection_to_ledger(collection, user):
    """post collection to ledger."""
    collection = type(collection).objects.select_for_update().select_related("assessment__organization").get(pk=collection.pk)
    if collection.posted_to_ledger:
        return collection.settlement_journal
    assessment = collection.assessment
    cfg = get_posting_configuration(assessment.organization)

    journal = create_source_journal(
        organization=assessment.organization,
        date=collection.collection_date,
        description=f"Revenue receipt settlement {collection.reference}",
        source_module="revenue_collection",
        source_reference=collection.reference,
        user=user,
        lines=[
            {
                "account": cfg.default_bank_account,
                "description": collection.external_reference or collection.reference,
                "debit": collection.amount, "credit": Decimal("0.00")
            },
            {
                "account": cfg.accounts_receivable_account,
                "description": f"Settle receivable {assessment.reference}",
                "debit": Decimal("0.00"), "credit": collection.amount
            },
        ],
        auto_post=True,
    )
    collection.posted_to_ledger = True
    collection.settlement_journal = journal
    collection.save(update_fields=["posted_to_ledger","settlement_journal"])
    AuditLog.objects.create(
        user=user, action="post", module="revenue",
        record_reference=collection.reference,
        description=f"Revenue collection posted through AR control to GL as {journal.reference}."
    )
    return journal
