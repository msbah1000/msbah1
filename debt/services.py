"""Module: services.
"""
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from audit.models import AuditLog
from coa.models import Account
from ledger.models import JournalEntry, JournalLine, AccountingPeriod

def _seq(prefix, fiscal_year=None):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix, fiscal_year=fiscal_year)

@transaction.atomic
def receive_disbursement(item, user):
    """receive disbursement."""
    item = type(item).objects.select_for_update().select_related("bank_account","loan").get(pk=item.pk)
    if item.status == "received":
        return item
    item.local_currency_amount = item.amount * item.exchange_rate
    acct = type(item.bank_account).objects.select_for_update().get(pk=item.bank_account_id)
    acct.current_balance += item.local_currency_amount
    acct.save(update_fields=["current_balance"])
    item.status = "received"
    if not item.received_date:
        item.received_date = timezone.now().date()
    item.save(update_fields=["local_currency_amount","status","received_date"])
    AuditLog.objects.create(
        user=user, action="approve", module="debt",
        record_reference=item.reference,
        description=f"Debt disbursement received for {item.loan.reference}."
    )
    return item

@transaction.atomic
def process_debt_service_payment(payment, user):
    """process debt service payment."""
    payment = type(payment).objects.select_for_update().select_related("schedule","loan","treasury_bank_account").get(pk=payment.pk)
    if getattr(payment, "posted_to_ledger", False) or getattr(payment, "status", "") == "paid":
        return payment
    schedule = type(payment.schedule).objects.select_for_update().get(pk=payment.schedule_id)
    payment.full_clean()

    acct = type(payment.treasury_bank_account).objects.select_for_update().get(pk=payment.treasury_bank_account_id)
    if acct.current_balance < payment.total_payment:
        raise ValueError("Insufficient Treasury cash for debt service payment.")
    acct.current_balance -= payment.total_payment
    acct.save(update_fields=["current_balance"])

    schedule.principal_paid += payment.principal_paid
    schedule.interest_paid += payment.interest_paid
    schedule.fees_paid += payment.fees_paid
    schedule.status = "paid" if schedule.outstanding_amount == 0 else "partially_paid"
    schedule.save(update_fields=["principal_paid","interest_paid","fees_paid","status"])

    payment.save()
    AuditLog.objects.create(
        user=user, action="approve", module="debt",
        record_reference=payment.reference,
        description=f"Debt service payment processed for {payment.loan.reference}."
    )
    return payment

@transaction.atomic
def post_debt_payment_to_ledger(payment, user):
    """post debt payment to ledger."""
    payment = type(payment).objects.select_for_update().select_related("loan__borrower").get(pk=payment.pk)
    if payment.posted_to_ledger:
        return JournalEntry.objects.filter(source_module="debt", source_reference=payment.reference).order_by("-id").first()

    fy = AccountingPeriod.objects.filter(
        start_date__lte=payment.payment_date,
        end_date__gte=payment.payment_date,
        is_open=True
    ).select_related("fiscal_year").first()
    if not fy:
        raise ValueError("No open accounting period for payment date.")

    liability = Account.objects.filter(account_type="liability", posting_allowed=True, active=True).first()
    expense = Account.objects.filter(account_type="expense", posting_allowed=True, active=True).first()
    cash = Account.objects.filter(account_type="asset", posting_allowed=True, active=True).first()
    if not all([liability, expense, cash]):
        raise ValueError("Required liability, expense and cash accounts must exist.")

    journal = JournalEntry.objects.create(
        reference=_seq("JV", fy.fiscal_year),
        date=payment.payment_date,
        period=fy,
        description=f"Debt service payment {payment.reference}",
        organization=payment.loan.borrower,
        status="posted",
        source_module="debt",
        source_reference=payment.reference,
        created_by=user,
        approved_by=user,
        posted_at=timezone.now(),
    )
    if payment.principal_paid:
        JournalLine.objects.create(
            journal=journal, account=liability,
            description="Principal repayment",
            debit=payment.principal_paid, credit=0
        )
    if payment.interest_paid + payment.fees_paid:
        JournalLine.objects.create(
            journal=journal, account=expense,
            description="Interest and debt service fees",
            debit=payment.interest_paid + payment.fees_paid, credit=0
        )
    JournalLine.objects.create(
        journal=journal, account=cash,
        description="Cash/Bank outflow",
        debit=0, credit=payment.total_payment
    )

    payment.posted_to_ledger = True
    payment.save(update_fields=["posted_to_ledger"])
    AuditLog.objects.create(
        user=user, action="post", module="debt",
        record_reference=payment.reference,
        description=f"Debt service posted to General Ledger as {journal.reference}."
    )
    return journal
