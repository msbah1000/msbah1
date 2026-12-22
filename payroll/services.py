"""Module: services.
"""
from workflow.services import create_approval_request
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum, Count
from django.utils import timezone
from audit.models import AuditLog
from workflow.models import ApprovalRequest
from ledger.models import JournalEntry, JournalLine
from coa.models import Account
from .models import (
    Employee, PayrollRun, PayrollEntry, PayrollValidationIssue,
    PayrollPaymentBatch, PayrollPaymentItem
)

def _seq(prefix, fiscal_year=None):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix, fiscal_year=fiscal_year)


def _calc_allowance(employee, basic):
    """calc allowance."""
    # Sum active employee allowances; supports fixed amount and percent-of-basic.
    total = Decimal("0.00")
    for ea in employee.allowances.filter(active=True).select_related("allowance_type"):
        t = ea.allowance_type
        if t.calculation_method == "percent_basic":
            total += basic * ea.value / Decimal("100")
        else:
            total += ea.value
    return total

def _calc_deduction(employee, basic, gross):
    """calc deduction."""
    # Sum active employee deductions; supports fixed, percent-of-basic, percent-of-gross.
    total = Decimal("0.00")
    for ed in employee.deductions.filter(active=True).select_related("deduction_type"):
        t = ed.deduction_type
        if t.calculation_method == "percent_gross":
            total += gross * ed.value / Decimal("100")
        elif t.calculation_method == "percent_basic":
            total += basic * ed.value / Decimal("100")
        else:
            total += ed.value
    return total

@transaction.atomic
def calculate_payroll(run, user):
    """calculate payroll."""
    run = PayrollRun.objects.select_for_update().get(pk=run.pk)
    # Recalculate replaces existing entries so the run reflects current employee/assignment data.
    if run.status not in {"draft","calculated"}:
        raise ValueError("Only draft/calculated payroll runs can be recalculated.")
    run.entries.all().delete()
    # Scope to active employees; when run is MDA-specific, only that organization's employees.
    employees = Employee.objects.filter(status="active")
    if run.organization_id:
        employees = employees.filter(organization=run.organization)

    gross_total = Decimal("0.00")
    deduction_total = Decimal("0.00")
    net_total = Decimal("0.00")

    for emp in employees.select_related("grade","post"):
        # Gross = basic + allowances; net = gross - deductions (can be negative, flagged in validation).
        basic = emp.grade.basic_salary
        allowances = _calc_allowance(emp, basic)
        gross = basic + allowances
        deductions = _calc_deduction(emp, basic, gross)
        net = gross - deductions
        PayrollEntry.objects.create(
            payroll_run=run,
            employee=emp,
            basic_salary=basic,
            allowances_total=allowances,
            gross_pay=gross,
            deductions_total=deductions,
            net_pay=net,
            bank_account_number=emp.bank_account_number,
        )
        gross_total += gross
        deduction_total += deductions
        net_total += net

    run.gross_total = gross_total
    run.deduction_total = deduction_total
    run.net_total = net_total
    run.status = "calculated"
    run.save(update_fields=["gross_total","deduction_total","net_total","status"])

    AuditLog.objects.create(
        user=user, action="update", module="payroll",
        record_reference=run.reference, description="Payroll calculated."
    )
    return run

def validate_payroll(run, user):
    """validate payroll."""
    # Rebuild validation issues each time to keep status current.
    run.validation_issues.all().delete()
    entries = run.entries.select_related("employee","employee__post")

    # Detect duplicate bank accounts within the same payroll run (critical).
    dup_banks = entries.values("bank_account_number").annotate(c=Count("id")).filter(c__gt=1)
    duplicate_accounts = {x["bank_account_number"] for x in dup_banks}

    # Duplicate NIDs at master level (normally prevented by unique constraint, kept as integrity check)
    seen_nids = set()

    critical_count = 0
    for entry in entries:
        emp = entry.employee
        notes = []  # human-readable reasons collected per entry

        if entry.bank_account_number in duplicate_accounts:
            notes.append("Duplicate bank account detected within payroll run.")
            PayrollValidationIssue.objects.create(
                payroll_run=run, employee=emp, issue_code="DUP_BANK",
                description="Duplicate bank account number detected in payroll run.", severity="critical"
            )
            critical_count += 1

        if emp.national_id in seen_nids:
            notes.append("Duplicate national ID detected.")
            PayrollValidationIssue.objects.create(
                payroll_run=run, employee=emp, issue_code="DUP_NID",
                description="Duplicate national ID detected.", severity="critical"
            )
            critical_count += 1
        seen_nids.add(emp.national_id)

        if emp.post.status != "approved":
            notes.append("Employee occupies a non-approved establishment post.")
            PayrollValidationIssue.objects.create(
                payroll_run=run, employee=emp, issue_code="POST_NOT_APPROVED",
                description="Employee occupies a non-approved establishment post.", severity="critical"
            )
            critical_count += 1

        if emp.status != "active":
            notes.append("Employee status is not active.")
            PayrollValidationIssue.objects.create(
                payroll_run=run, employee=emp, issue_code="EMP_NOT_ACTIVE",
                description=f"Employee status is {emp.status}.", severity="critical"
            )
            critical_count += 1

        if entry.net_pay < 0:
            notes.append("Net pay is negative.")
            PayrollValidationIssue.objects.create(
                payroll_run=run, employee=emp, issue_code="NEG_NET",
                description="Calculated net pay is negative.", severity="critical"
            )
            critical_count += 1

        # Mark entry passed/exception; unresolved critical issues block submit.
        entry.validation_notes = " ".join(notes)
        entry.save(update_fields=["validation_status","validation_notes"])

    if critical_count:
        run.status = "calculated"
    else:
        run.status = "validated"
    run.save(update_fields=["status"])

    AuditLog.objects.create(
        user=user, action="update", module="payroll",
        record_reference=run.reference,
        description=f"Payroll validation completed with {critical_count} critical issue(s)."
    )
    return critical_count

@transaction.atomic
def submit_payroll(run, user):
    """submit payroll."""
    run = PayrollRun.objects.select_for_update().get(pk=run.pk)
    if run.status == "submitted":
        return run
    # Submission gate: only validated runs with no unresolved critical issues can move to approval.
    unresolved = run.validation_issues.filter(severity="critical", resolved=False).count()
    if run.status != "validated" or unresolved:
        raise ValueError("Payroll must pass validation with no unresolved critical issues.")
    run.status = "submitted"
    run.save(update_fields=["status"])
    create_approval_request(
        module="payroll", reference=run.reference,
        title=f"Payroll {run.description}", submitted_by=user, amount=run.net_total
    )
    return run

@transaction.atomic
def approve_payroll(run, user):
    """approve payroll."""
    run = PayrollRun.objects.select_for_update().get(pk=run.pk)
    if run.status == "approved":
        return run
    # Segregation of duties: preparer cannot approve their own payroll.
    if run.prepared_by_id == user.id and not getattr(user, "is_superuser", False):
        raise ValueError("Segregation of duties: payroll preparer cannot approve the run.")
    if run.status != "submitted":
        raise ValueError("Payroll must be submitted before approval.")
    run.status = "approved"
    run.approved_by = user
    run.approved_at = timezone.now()
    run.save(update_fields=["status","approved_by","approved_at"])
    ApprovalRequest.objects.filter(reference=run.reference, status="pending").update(
        status="approved", decided_at=timezone.now()
    )
    AuditLog.objects.create(
        user=user, action="approve", module="payroll",
        record_reference=run.reference, description="Payroll run approved."
    )
    return run

@transaction.atomic
def create_payment_batch(run, bank_account, user):
    """create payment batch."""
    run = PayrollRun.objects.select_for_update().get(pk=run.pk)
    bank_account = type(bank_account).objects.select_for_update().get(pk=bank_account.pk)
    # Payment batch is generated only after approval and only if Treasury cash is sufficient.
    if run.status == "payment_ready" and hasattr(run, "payment_batch"):
        return run.payment_batch
    if run.status != "approved":
        raise ValueError("Only approved payroll can generate a payment batch.")
    if bank_account.current_balance < run.net_total:
        raise ValueError(
            f"Insufficient Treasury cash. Available D{bank_account.current_balance:,.2f}; payroll D{run.net_total:,.2f}."
        )
    # Idempotent: return existing batch if already generated.
    existing = PayrollPaymentBatch.objects.filter(payroll_run=run).order_by("-id").first()
    if existing:
        return existing

    batch = PayrollPaymentBatch.objects.create(
        reference=_seq("PAYB", run.fiscal_year),
        payroll_run=run,
        treasury_bank_account=bank_account,
        total_amount=run.net_total,
        status="generated",
        generated_by=user,
    )
    for entry in run.entries.select_related("employee"):
        emp = entry.employee
        PayrollPaymentItem.objects.create(
            batch=batch,
            payroll_entry=entry,
            employee_name=emp.full_name,
            bank_name=emp.bank_name,
            bank_account_number=emp.bank_account_number,
            amount=entry.net_pay,
        )
    run.status = "payment_ready"
    run.save(update_fields=["status"])
    return batch

@transaction.atomic
def release_payment_batch(batch, user, bank_file_reference=""):
    """release payment batch."""
    batch = PayrollPaymentBatch.objects.select_for_update().select_related("treasury_bank_account", "payroll_run").get(pk=batch.pk)
    if batch.status == "released":
        return batch
    # Release is the point where Treasury cash is debited; re-check balance at release time.
    if batch.status != "generated":
        raise ValueError("Payroll payment batch must be generated before release.")
    acct = type(batch.treasury_bank_account).objects.select_for_update().get(pk=batch.treasury_bank_account_id)
    if acct.current_balance < batch.total_amount:
        raise ValueError("Insufficient Treasury cash at release time.")
    acct.current_balance -= batch.total_amount
    acct.save(update_fields=["current_balance"])
    batch.status = "released"
    batch.bank_file_reference = bank_file_reference or ""
    batch.save(update_fields=["status","bank_file_reference"])
    AuditLog.objects.create(
        user=user, action="approve", module="payroll",
        record_reference=batch.reference,
        description=f"Payroll payment batch released for D{batch.total_amount}."
    )
    return batch

@transaction.atomic
def post_payroll_to_ledger(run, user):
    """post payroll to ledger."""
    run = PayrollRun.objects.select_for_update().select_related("period", "fiscal_year", "organization").get(pk=run.pk)
    # Posting creates the accounting effect (expense/liability) once; guard against double-posting.
    if run.status == "posted" or run.posted_at:
        existing = JournalEntry.objects.filter(source_module="payroll", source_reference=run.reference).order_by("-id").first()
        return existing
    if run.status not in {"payment_ready","approved"}:
        raise ValueError("Payroll must be approved before ledger posting.")

    from ledger.services import get_posting_configuration
    cfg = get_posting_configuration(run.organization)
    expense_account = cfg.default_expense_account or Account.objects.filter(account_type="expense", posting_allowed=True, active=True).first()
    liability_account = cfg.default_liability_account or Account.objects.filter(account_type="liability", posting_allowed=True, active=True).first()
    if not expense_account or not liability_account:
        raise ValueError("Payroll expense and liability accounts must be configured in Posting Configuration.")

    journal = JournalEntry.objects.create(
        reference=_seq("JV", run.fiscal_year),
        date=run.period.end_date,
        period=run.period,
        description=f"Payroll posting {run.reference}",
        organization=run.organization or Employee.objects.filter(status="active").first().organization,
        status="posted",
        source_module="payroll",
        source_reference=run.reference,
        created_by=user,
        approved_by=user,
        posted_at=timezone.now(),
    )
    JournalLine.objects.create(
        journal=journal, account=expense_account,
        description=f"Payroll gross expense {run.reference}",
        debit=run.gross_total, credit=0
    )
    JournalLine.objects.create(
        journal=journal, account=liability_account,
        description=f"Payroll deductions and net payable {run.reference}",
        debit=0, credit=run.gross_total
    )
    run.status = "posted"
    run.posted_at = timezone.now()
    run.save(update_fields=["status","posted_at"])

    AuditLog.objects.create(
        user=user, action="post", module="payroll",
        record_reference=run.reference, description=f"Payroll posted to General Ledger as {journal.reference}."
    )
    return journal
