"""Module: services.
"""
from internal_controls.services import enforce_sod
from decimal import Decimal
from hashlib import sha256
import csv
from io import TextIOWrapper

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from audit.models import AuditLog
from core.sequences import next_reference
from core.tenancy import is_agd_user
from ledger.services import create_source_journal
from payables.services import mark_voucher_paid
from workflow.services import create_approval_request
from workflow.models import ApprovalRequest

from payables.models import PaymentVoucher
from .models import (
    GovernmentBankAccount, PaymentBatch, PaymentBatchItem,
    BankStatement, BankStatementLine, BankReconciliation,
    TreasuryCashForecast, PaymentSchedule, TreasuryTransfer,
    BankStatementImport, ReconciliationException, DailyTreasuryPosition,
)

def _seq(prefix, fiscal_year=None):
    """seq."""
    return next_reference(prefix, fiscal_year=fiscal_year)

def require_agd(user):
    """require agd."""
    if not is_agd_user(user):
        raise PermissionError("This Treasury operation is restricted to AGD (Accountant General's Department).")

def recalc_batch_total(batch):
    """recalc batch total."""
    total=batch.items.aggregate(v=Sum("amount"))["v"] or Decimal("0.00")
    batch.total_amount=total
    batch.save(update_fields=["total_amount"])
    return total

def validate_batch(batch):
    """validate batch."""
    # Validation checks business rules and records blocking issues.
    total=recalc_batch_total(batch)
    if total <= 0:
        raise ValueError("Payment batch must contain at least one voucher.")
    if not batch.bank_account.allow_payments:
        raise ValueError("Selected Government bank account is not enabled for payments.")
    spendable=batch.bank_account.current_balance-batch.bank_account.minimum_operating_balance
    if total > spendable:
        raise ValueError(
            f"Insufficient spendable Treasury cash. Balance D{batch.bank_account.current_balance:,.2f}; "
            f"minimum buffer D{batch.bank_account.minimum_operating_balance:,.2f}; batch D{total:,.2f}."
        )
    for item in batch.items.select_related("voucher"):
        if item.voucher.status != "authorized":
            raise ValueError(f"Voucher {item.voucher.reference} is not authorized.")
        if item.amount != item.voucher.net_amount:
            raise ValueError(f"Voucher {item.voucher.reference} amount mismatch.")

def submit_batch(batch,user):
    """submit batch."""
    # Submission moves record into approval workflow after validation checks.
    require_agd(user)
    validate_batch(batch)
    batch.status="submitted"
    batch.save(update_fields=["status"])
    create_approval_request(
        module="treasury",reference=batch.reference,
        title=f"Treasury Payment Batch {batch.reference}",
        submitted_by=user,amount=batch.total_amount,
        organization=user.organization,transaction_type="payment_batch"
    )
    AuditLog.objects.create(
        user=user,action="update",module="treasury",
        record_reference=batch.reference,description="Treasury payment batch submitted."
    )

def approve_batch(batch,user):
    """approve batch."""
    # Approval step enforces status/permission/segregation rules before state change.
    require_agd(user)
    enforce_sod(
        module="treasury", transaction_type="payment_batch",
        role_users={"preparer": batch.prepared_by, "approver": user},
    )
    validate_batch(batch)
    batch.status="approved";batch.approved_by=user;batch.approved_at=timezone.now()
    batch.save(update_fields=["status","approved_by","approved_at"])
    ApprovalRequest.objects.filter(reference=batch.reference,status="pending").update(
        status="approved",decided_at=timezone.now()
    )
    AuditLog.objects.create(
        user=user,action="approve",module="treasury",
        record_reference=batch.reference,description="Treasury payment batch approved."
    )

@transaction.atomic
def release_batch(batch,user):
    """release batch."""
    # Release executes the financial action (e.g. cash/budget effect) after checks.
    require_agd(user)
    batch = PaymentBatch.objects.select_for_update().get(pk=batch.pk)
    if batch.status == "released":
        return batch
    if not (batch.bank_reference or "").strip():
        raise ValueError("Bank reference is required before release.")
    if batch.status!="approved":
        raise ValueError("Batch must be approved before release.")
    enforce_sod(
        module="treasury", transaction_type="payment_batch",
        role_users={"approver": batch.approved_by, "releaser": user},
    )
    validate_batch(batch)

    account=GovernmentBankAccount.objects.select_for_update().get(pk=batch.bank_account_id)
    spendable=account.current_balance-account.minimum_operating_balance
    if batch.total_amount > spendable:
        raise ValueError("Insufficient Treasury cash at release time.")

    # Cash remains book cash until bank confirms individual payment. We therefore do
    # not reduce the account balance at batch release; settlement occurs at payment completion.
    batch.status="released";batch.released_by=user;batch.released_at=timezone.now()
    batch.save(update_fields=["status","released_by","released_at"])
    batch.items.exclude(status="paid").update(status="released")
    AuditLog.objects.create(
        user=user,action="approve",module="treasury",
        record_reference=batch.reference,
        description=f"Batch released to bank for D{batch.total_amount}."
    )
    return batch

@transaction.atomic
def complete_payment_item(item,user,bank_reference):
    """complete payment item."""
    require_agd(user)
    item = PaymentBatchItem.objects.select_for_update().select_related("batch", "voucher").get(pk=item.pk)
    batch = PaymentBatch.objects.select_for_update().get(pk=item.batch_id)
    if item.status == "paid":
        return item
    if item.status!="released":
        raise ValueError("Payment item must be released before completion.")
    if not (bank_reference or "").strip():
        raise ValueError("Bank reference is required.")
    bank_reference = bank_reference.strip()

    acct=GovernmentBankAccount.objects.select_for_update().get(pk=batch.bank_account_id)
    if not acct.gl_account_id:
        raise ValueError("Treasury bank account is not mapped to a General Ledger account.")
    if item.amount > acct.current_balance-acct.minimum_operating_balance:
        raise ValueError("Insufficient Treasury cash for confirmed payment.")

    # payables.mark_voucher_paid creates the GL AP settlement journal.
    mark_voucher_paid(item.voucher,user,bank_reference,bank_gl_account=acct.gl_account)

    item.status="paid";item.bank_reference=bank_reference
    item.save(update_fields=["status","bank_reference"])

    acct.current_balance -= item.amount
    acct.save(update_fields=["current_balance"])

    schedule=PaymentSchedule.objects.filter(voucher=item.voucher).first()
    if schedule and schedule.status != "paid":
        schedule.status="paid"
        schedule.save(update_fields=["status"])

    if not batch.items.exclude(status="paid").exists():
        batch.status="completed"
        batch.save(update_fields=["status"])
    return item

@transaction.atomic
def schedule_authorized_voucher(voucher,user,scheduled_date,priority=3,reason=""):
    """schedule authorized voucher."""
    require_agd(user)
    voucher = PaymentVoucher.objects.select_for_update().get(pk=voucher.pk)
    if voucher.status!="authorized":
        raise ValueError("Only fully authorized vouchers may be scheduled.")
    existing = PaymentSchedule.objects.filter(voucher=voucher).exclude(status="cancelled").order_by("-id").first()
    if existing:
        return existing
    return PaymentSchedule.objects.create(
        voucher=voucher,
        reference=_seq("TPS"),
        scheduled_date=scheduled_date,
        priority=priority,
        reason=reason,
        scheduled_by=user,
    )

@transaction.atomic
def approve_schedule(schedule,user):
    """approve schedule."""
    # Approval step enforces status/permission/segregation rules before state change.
    require_agd(user)
    schedule = PaymentSchedule.objects.select_for_update().get(pk=schedule.pk)
    if schedule.status == "approved":
        return schedule
    if schedule.scheduled_by_id==user.id:
        raise ValueError("Schedule preparer cannot approve the same payment schedule.")
    if schedule.status!="queued":
        raise ValueError("Only queued schedules can be approved.")
    schedule.status="approved";schedule.approved_by=user
    schedule.save(update_fields=["status","approved_by"])
    return schedule

@transaction.atomic
def submit_transfer(transfer,user):
    """submit transfer."""
    # Submission moves record into approval workflow after validation checks.
    require_agd(user)
    transfer.full_clean()
    if transfer.status!="draft":
        raise ValueError("Only draft transfers can be submitted.")
    transfer.status="submitted";transfer.submitted_at=timezone.now()
    transfer.save(update_fields=["status","submitted_at"])
    create_approval_request(
        module="treasury",reference=transfer.reference,title=f"Treasury Transfer {transfer.reference}",
        submitted_by=user,amount=transfer.amount,organization=user.organization,
        transaction_type="treasury_transfer"
    )

@transaction.atomic
def approve_transfer(transfer,user):
    """approve transfer."""
    # Approval step enforces status/permission/segregation rules before state change.
    require_agd(user)
    if transfer.prepared_by_id==user.id:
        raise ValueError("Transfer preparer cannot approve the transfer.")
    if transfer.status!="submitted":
        raise ValueError("Transfer must be submitted first.")
    transfer.full_clean()
    transfer.status="approved";transfer.approved_by=user;transfer.approved_at=timezone.now()
    transfer.save(update_fields=["status","approved_by","approved_at"])

@transaction.atomic
def execute_transfer(transfer,user):
    """execute transfer."""
    require_agd(user)
    if transfer.status!="approved":
        raise ValueError("Transfer must be approved before execution.")
    if transfer.approved_by_id==user.id:
        raise ValueError("Transfer approver cannot execute the same transfer.")

    source=GovernmentBankAccount.objects.select_for_update().get(pk=transfer.from_account_id)
    target=GovernmentBankAccount.objects.select_for_update().get(pk=transfer.to_account_id)
    if source.gl_account_id is None or target.gl_account_id is None:
        raise ValueError("Both bank accounts require GL natural-account mappings.")
    if transfer.amount > source.current_balance-source.minimum_operating_balance:
        raise ValueError("Insufficient source-account cash.")

    journal=create_source_journal(
        organization=user.organization,
        date=transfer.transfer_date,
        description=f"Treasury bank transfer {transfer.reference}",
        source_module="treasury_transfer",
        source_reference=transfer.reference,
        user=user,
        lines=[
            {"account":target.gl_account,"description":transfer.purpose,"debit":transfer.amount,"credit":Decimal("0.00")},
            {"account":source.gl_account,"description":transfer.purpose,"debit":Decimal("0.00"),"credit":transfer.amount},
        ],
        auto_post=True,
    )
    source.current_balance-=transfer.amount
    target.current_balance+=transfer.amount
    source.save(update_fields=["current_balance"])
    target.save(update_fields=["current_balance"])

    transfer.status="executed";transfer.executed_by=user;transfer.executed_at=timezone.now();transfer.journal=journal
    transfer.save(update_fields=["status","executed_by","executed_at","journal"])

@transaction.atomic
def create_batch_from_schedules(*, schedules, bank_account, batch_date, description, user):
    """create batch from schedules."""
    # Creates a new record/document in controlled initial state.
    require_agd(user)
    schedules=list(schedules)
    if not schedules:
        raise ValueError("Select at least one approved scheduled payment.")
    if not bank_account.allow_payments:
        raise ValueError("Selected bank account is not enabled for payments.")

    batch=PaymentBatch.objects.create(
        reference=_seq("TB"),bank_account=bank_account,batch_date=batch_date,
        description=description,prepared_by=user
    )
    for schedule in schedules:
        if schedule.status!="approved":
            raise ValueError(f"Payment schedule {schedule.reference} is not approved.")
        voucher=schedule.voucher
        if voucher.status!="authorized":
            raise ValueError(f"Voucher {voucher.reference} is no longer authorized.")
        PaymentBatchItem.objects.create(
            batch=batch,voucher=voucher,amount=voucher.net_amount
        )
        schedule.status="batched"
        schedule.save(update_fields=["status"])

    validate_batch(batch)
    return batch


def auto_match_statement(statement):
    """
    Match Treasury bank debits to paid Government payments and bank credits
    to AR/revenue receipts using transaction reference + amount.
    """
    # Matching links related records using keys/tolerance rules.
    matches=0
    for line in statement.lines.filter(matched=False):
        # Outgoing Government payments.
        if line.debit > 0:
            candidates=PaymentBatchItem.objects.filter(
                status="paid",amount=line.debit
            ).exclude(bank_lines__statement=statement)
            if line.bank_reference:
                candidates=candidates.filter(bank_reference=line.bank_reference)
            item=candidates.order_by("id").first()
            if item:
                line.matched=True
                line.matched_payment=item
                line.matched_source_module="accounts_payable_payment"
                line.matched_source_reference=item.voucher.reference
                line.save(update_fields=[
                    "matched","matched_payment",
                    "matched_source_module","matched_source_reference"
                ])
                matches+=1
                continue

        # Incoming Accounts Receivable receipts.
        if line.credit > 0:
            try:
                from receivables.models import ReceivableReceipt
                receipts=ReceivableReceipt.objects.filter(
                    organization=statement.bank_account.organization,
                    amount=line.credit
                )
                if line.bank_reference:
                    receipts=receipts.filter(external_reference=line.bank_reference)
                receipt=receipts.order_by("id").first()
                if receipt:
                    line.matched=True
                    line.matched_source_module="accounts_receivable_receipt"
                    line.matched_source_reference=receipt.reference
                    line.save(update_fields=[
                        "matched","matched_source_module","matched_source_reference"
                    ])
                    matches+=1
                    continue
            except Exception:
                pass

            # Incoming Revenue collections.
            try:
                from revenue.models import RevenueCollection
                collections=RevenueCollection.objects.filter(
                    assessment__organization=statement.bank_account.organization,
                    amount=line.credit
                )
                if line.bank_reference:
                    collections=collections.filter(external_reference=line.bank_reference)
                collection=collections.order_by("id").first()
                if collection:
                    line.matched=True
                    line.matched_source_module="revenue_collection"
                    line.matched_source_reference=collection.reference
                    line.save(update_fields=[
                        "matched","matched_source_module","matched_source_reference"
                    ])
                    matches+=1
            except Exception:
                pass
    return matches

def build_reconciliation(statement,user):
    """build reconciliation."""
    require_agd(user)
    account=statement.bank_account
    unmatched_debits=statement.lines.filter(matched=False,debit__gt=0).aggregate(v=Sum("debit"))["v"] or Decimal("0")
    unmatched_credits=statement.lines.filter(matched=False,credit__gt=0).aggregate(v=Sum("credit"))["v"] or Decimal("0")

    outstanding=PaymentBatchItem.objects.filter(
        batch__bank_account=account,status="released"
    ).aggregate(v=Sum("amount"))["v"] or Decimal("0")

    book_balance=account.current_balance
    statement_balance=statement.closing_balance
    deposits_in_transit=Decimal("0")
    other_adjustments=unmatched_credits-unmatched_debits
    adjusted=statement_balance-outstanding+deposits_in_transit+other_adjustments
    difference=book_balance-adjusted

    rec=BankReconciliation.objects.create(
        reference=_seq("BRC"),
        bank_account=account,statement=statement,
        reconciliation_date=statement.statement_date,
        book_balance=book_balance,statement_balance=statement_balance,
        outstanding_payments=outstanding,deposits_in_transit=deposits_in_transit,
        other_adjustments=other_adjustments,
        adjusted_bank_balance=adjusted,difference=difference,
        prepared_by=user
    )

    for line in statement.lines.filter(matched=False):
        ReconciliationException.objects.get_or_create(
            bank_account=account,statement_line=line,status="open",
            defaults={
                "exception_type":"unmatched_bank",
                "description":f"Unmatched bank statement line: {line.description}",
                "amount":abs(line.amount),
            }
        )
    return rec

def review_reconciliation(rec,user):
    """review reconciliation."""
    require_agd(user)
    enforce_sod(
        module="treasury", transaction_type="bank_reconciliation",
        role_users={"preparer": rec.prepared_by, "reviewer": user},
    )
    if rec.status!="draft":
        raise ValueError("Only draft reconciliations can be reviewed.")
    rec.status="reviewed";rec.reviewed_by=user
    rec.save(update_fields=["status","reviewed_by"])

def approve_reconciliation(rec,user):
    """approve reconciliation."""
    # Approval step enforces status/permission/segregation rules before state change.
    require_agd(user)
    if rec.status!="reviewed":
        raise ValueError("Reconciliation must be reviewed first.")
    enforce_sod(
        module="treasury", transaction_type="bank_reconciliation",
        role_users={
            "preparer": rec.prepared_by,
            "reviewer": rec.reviewed_by,
            "approver": user,
        },
    )
    if rec.prepared_by_id == user.id:
        raise ValueError("Final approver must also be different from the preparer.")
    if rec.difference != 0:
        raise ValueError("Bank reconciliation difference must be zero before approval.")
    if rec.statement.lines.filter(matched=False).exists():
        raise ValueError("Unmatched statement lines remain.")
    rec.status="approved";rec.approved_by=user
    rec.save(update_fields=["status","approved_by"])
    rec.statement.status="reconciled";rec.statement.save(update_fields=["status"])
    rec.bank_account.last_reconciled_date=rec.reconciliation_date
    rec.bank_account.save(update_fields=["last_reconciled_date"])

def calculate_daily_treasury_position(position_date):
    """calculate daily treasury position."""
    # Calculation rebuilds derived totals from source lines/master data.
    total_cash=GovernmentBankAccount.objects.filter(status="active",is_tsa_member=True).aggregate(v=Sum("current_balance"))["v"] or Decimal("0")
    scheduled=PaymentSchedule.objects.filter(
        scheduled_date__lte=position_date,status__in=["queued","approved"]
    ).aggregate(v=Sum("voucher__net_amount"))["v"] or Decimal("0")
    forecast= TreasuryCashForecast.objects.filter(
        forecast_date__lte=position_date,status__in=["approved","locked"]
    ).order_by("-forecast_date").first()
    inflows=forecast.expected_inflows if forecast else Decimal("0")
    outflows=forecast.expected_outflows if forecast else Decimal("0")
    buffer=forecast.minimum_cash_buffer if forecast else Decimal("0")
    available=total_cash+inflows-outflows-scheduled-buffer
    obj,_=DailyTreasuryPosition.objects.update_or_create(
        position_date=position_date,
        defaults={
            "total_bank_cash":total_cash,"scheduled_payments":scheduled,
            "forecast_inflows":inflows,"forecast_outflows":outflows,
            "minimum_buffer":buffer,"available_cash":available,
        }
    )
    return obj

def process_csv_statement_import(import_record,user):
    """process csv statement import."""
    # Import maps external/source rows into internal models with normalization.
    require_agd(user)
    if not import_record.source_file:
        raise ValueError("CSV source file is required.")

    h=sha256()
    import_record.source_file.open("rb")
    for chunk in import_record.source_file.chunks():
        h.update(chunk)
    digest=h.hexdigest()
    import_record.source_file.seek(0)

    if BankStatementImport.objects.exclude(pk=import_record.pk).filter(source_hash=digest,status="processed").exists():
        raise ValueError("This bank statement file appears to have already been processed.")

    wrapper=TextIOWrapper(import_record.source_file.file,encoding="utf-8-sig")
    reader=csv.DictReader(wrapper)
    required={"transaction_date","description","debit","credit"}
    if not required.issubset(set(reader.fieldnames or [])):
        raise ValueError("CSV must contain transaction_date, description, debit and credit columns.")

    rows=list(reader)
    if not rows:
        raise ValueError("CSV contains no bank transactions.")

    from datetime import date
    tx_dates=[]
    for row in rows:
        tx_dates.append(date.fromisoformat(row["transaction_date"]))

    statement=BankStatement.objects.create(
        reference=_seq("BST"),
        bank_account=import_record.bank_account,
        statement_date=max(tx_dates),
        opening_balance=Decimal("0.00"),
        closing_balance=Decimal("0.00"),
        status="imported",
        imported_by=user,
    )
    debit_total=Decimal("0");credit_total=Decimal("0")
    for row in rows:
        debit=Decimal(row.get("debit") or "0")
        credit=Decimal(row.get("credit") or "0")
        debit_total+=debit;credit_total+=credit
        BankStatementLine.objects.create(
            statement=statement,
            transaction_date=date.fromisoformat(row["transaction_date"]),
            value_date=date.fromisoformat(row["value_date"]) if row.get("value_date") else None,
            bank_reference=row.get("bank_reference","").strip(),
            description=row["description"].strip(),
            debit=debit,credit=credit,
        )
    statement.opening_balance=import_record.bank_account.current_balance-credit_total+debit_total
    statement.closing_balance=statement.opening_balance+credit_total-debit_total
    statement.save(update_fields=["opening_balance","closing_balance"])

    import_record.source_hash=digest;import_record.row_count=len(rows)
    import_record.status="processed";import_record.processed_at=timezone.now()
    import_record.save(update_fields=["source_hash","row_count","status","processed_at"])
    return statement
