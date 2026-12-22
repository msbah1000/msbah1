"""Module: services.
"""
from workflow.services import create_approval_request
from datetime import timedelta
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from audit.models import AuditLog
from workflow.models import ApprovalRequest
from commitments.models import Commitment
from commitments.services import check_budget, approve_commitment
from ledger.models import JournalEntry, JournalLine, AccountingPeriod
from coa.models import Account

def _seq(prefix, fiscal_year=None):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix, fiscal_year=fiscal_year)


@transaction.atomic
def submit_advance(advance, user):
    """submit advance."""
    advance = type(advance).objects.select_for_update().get(pk=advance.pk)
    if advance.status == "submitted":
        return advance
    if advance.status != "draft":
        raise ValueError("Only draft advances can be submitted.")
    passed, available = check_budget(
        budget_line=advance.budget_line,
        amount=advance.amount_requested,
        organization=advance.organization,
        user=user,
        transaction_type="staff_advance",
        transaction_reference=advance.reference
    )
    if not passed:
        raise ValueError(f"Insufficient budget. Available D{available:,.2f}.")
    advance.status = "submitted"
    advance.save(update_fields=["status"])
    create_approval_request(
        module="advances",
        reference=advance.reference,
        title=f"Staff Advance - {advance.employee_name}",
        submitted_by=user,
        amount=advance.amount_requested
    )
    return advance

@transaction.atomic
def approve_advance(advance, user):
    """approve advance."""
    advance = type(advance).objects.select_for_update().select_related("advance_type","organization","fiscal_year","budget_line","requested_by").get(pk=advance.pk)
    if advance.status == "approved":
        return advance
    if advance.status != "submitted":
        raise ValueError("Only submitted advances can be approved.")
    if advance.requested_by_id == user.id and not getattr(user, "is_superuser", False):
        raise ValueError("Segregation of duties: requester cannot approve own advance.")
    commitment = Commitment.objects.create(
        reference=_seq("COM", advance.fiscal_year),
        organization=advance.organization,
        fiscal_year=advance.fiscal_year,
        budget_line=advance.budget_line,
        commitment_type="other",
        description=f"Staff advance {advance.reference}: {advance.purpose}",
        beneficiary=advance.employee_name,
        amount=advance.amount_requested,
        source_reference=advance.reference,
        created_by=advance.requested_by,
        status="submitted",
    )
    approve_commitment(commitment, user)

    advance.amount_approved = advance.amount_requested
    advance.commitment = commitment
    advance.approved_by = user
    advance.status = "approved"
    advance.retirement_due_date = advance.request_date + timedelta(days=advance.advance_type.default_retirement_days)
    advance.save(update_fields=["amount_approved","commitment","approved_by","status","retirement_due_date"])
    ApprovalRequest.objects.filter(reference=advance.reference, status="pending").update(
        status="approved", decided_at=timezone.now()
    )
    AuditLog.objects.create(
        user=user, action="approve", module="advances",
        record_reference=advance.reference, description="Staff advance approved."
    )
    return advance

@transaction.atomic
def mark_advance_paid(advance, user):
    """mark advance paid."""
    advance = type(advance).objects.select_for_update().get(pk=advance.pk)
    if advance.status == "paid":
        return advance
    if advance.status != "approved":
        raise ValueError("Advance must be approved before payment.")
    advance.amount_paid = advance.amount_approved
    advance.status = "paid"
    advance.save(update_fields=["amount_paid","status"])
    AuditLog.objects.create(
        user=user, action="approve", module="advances",
        record_reference=advance.reference, description="Staff advance marked paid."
    )
    return advance

@transaction.atomic
def submit_retirement(retirement, user):
    """submit retirement."""
    retirement = type(retirement).objects.select_for_update().get(pk=retirement.pk)
    if retirement.status == "submitted":
        return retirement
    if retirement.status != "draft":
        raise ValueError("Only draft retirements can be submitted.")
    retirement.status = "submitted"
    retirement.save(update_fields=["status"])
    create_approval_request(
        module="advances",
        reference=retirement.reference,
        title=f"Advance Retirement {retirement.advance.reference}",
        submitted_by=user,
        amount=retirement.total_retired_value
    )
    return retirement

@transaction.atomic
def approve_retirement(retirement, user):
    """approve retirement."""
    retirement = type(retirement).objects.select_for_update().select_related("advance").get(pk=retirement.pk)
    if retirement.status == "approved":
        return retirement
    if retirement.status != "submitted":
        raise ValueError("Only submitted retirements can be approved.")
    if retirement.prepared_by_id == user.id and not getattr(user, "is_superuser", False):
        raise ValueError("Segregation of duties: preparer cannot approve retirement.")
    advance = type(retirement.advance).objects.select_for_update().get(pk=retirement.advance_id)
    value = retirement.total_retired_value
    if value > advance.outstanding_balance:
        raise ValueError("Retirement exceeds outstanding balance.")
    advance.amount_retired += value
    advance.status = "retired" if advance.amount_retired >= advance.amount_paid else "partially_retired"
    advance.save(update_fields=["amount_retired","status"])

    retirement.status = "approved"
    retirement.approved_by = user
    retirement.save(update_fields=["status","approved_by"])
    ApprovalRequest.objects.filter(reference=retirement.reference, status="pending").update(
        status="approved", decided_at=timezone.now()
    )
    AuditLog.objects.create(
        user=user, action="approve", module="advances",
        record_reference=retirement.reference, description="Advance retirement approved."
    )
    return retirement

@transaction.atomic
def process_petty_cash_transaction(txn):
    """process petty cash transaction."""
    txn = type(txn).objects.select_for_update().select_related("fund").get(pk=txn.pk)
    fund = type(txn.fund).objects.select_for_update().get(pk=txn.fund_id)
    if txn.transaction_type == "expense":
        if txn.amount > fund.current_balance:
            raise ValueError("Insufficient petty cash balance.")
        fund.current_balance -= txn.amount
    elif txn.transaction_type in {"replenishment","refund"}:
        fund.current_balance += txn.amount
        if fund.current_balance > fund.authorized_float:
            raise ValueError("Petty cash balance cannot exceed authorized float.")
    elif txn.transaction_type == "adjustment":
        fund.current_balance += txn.amount
    fund.save(update_fields=["current_balance"])
    txn.save()
    return fund

@transaction.atomic
def post_petty_cash_expense_to_ledger(txn, user):
    """post petty cash expense to ledger."""
    txn = type(txn).objects.select_for_update().select_related("fund__organization", "expense_account").get(pk=txn.pk)
    if txn.transaction_type != "expense":
        raise ValueError("Only petty cash expenses are posted by this routine.")
    existing = JournalEntry.objects.filter(source_module="petty_cash_expense", source_reference=txn.reference).order_by("-id").first()
    if existing:
        return existing
    period = AccountingPeriod.objects.filter(
        start_date__lte=txn.transaction_date,
        end_date__gte=txn.transaction_date,
        is_open=True
    ).select_related("fiscal_year").first()
    if not period:
        raise ValueError("No open accounting period for transaction date.")
    cash = Account.objects.filter(account_type="asset", posting_allowed=True, active=True).first()
    if not cash or not txn.expense_account:
        raise ValueError("Expense and cash accounts are required.")

    journal = JournalEntry.objects.create(
        reference=_seq("JV", period.fiscal_year),
        date=txn.transaction_date,
        period=period,
        description=f"Petty cash expense {txn.reference}",
        organization=txn.fund.organization,
        status="posted",
        source_module="petty_cash_expense",
        source_reference=txn.reference,
        created_by=user,
        approved_by=user,
        posted_at=timezone.now(),
    )
    JournalLine.objects.create(
        journal=journal, account=txn.expense_account,
        description=txn.description, debit=txn.amount, credit=0
    )
    JournalLine.objects.create(
        journal=journal, account=cash,
        description=f"Petty cash {txn.fund.code}", debit=0, credit=txn.amount
    )
    return journal

def flag_overdue_advances():
    """flag overdue advances."""
    from .models import StaffAdvance
    today = timezone.now().date()
    qs = StaffAdvance.objects.filter(
        status__in=["paid","partially_retired"],
        retirement_due_date__lt=today
    )
    return qs.update(status="overdue")
