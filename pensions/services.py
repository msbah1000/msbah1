"""Module: services.
"""
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from audit.models import AuditLog

def _seq(prefix):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix)


def calculate_retirement(case):
    """calculate retirement."""
    scheme = case.member.scheme
    if case.years_of_service < scheme.minimum_service_years:
        case.annual_pension = Decimal("0.00")
        case.monthly_pension = Decimal("0.00")
    else:
        case.annual_pension = case.final_pensionable_salary * case.years_of_service * scheme.accrual_rate
        case.monthly_pension = case.annual_pension / Decimal("12")
    case.gratuity_amount = case.final_pensionable_salary * case.years_of_service * Decimal("0.25")
    case.lump_sum_amount = case.gratuity_amount
    case.save(update_fields=["annual_pension","monthly_pension","gratuity_amount","lump_sum_amount"])
    return case

@transaction.atomic
def approve_retirement(case, user):
    """approve retirement."""
    case = type(case).objects.select_for_update().select_related("member__scheme","prepared_by").get(pk=case.pk)
    if case.status == "approved":
        return case
    if case.prepared_by_id == user.id and not getattr(user, "is_superuser", False):
        raise ValueError("Retirement case preparer cannot approve own case.")
    calculate_retirement(case)
    case.status = "approved"
    case.approved_by = user
    case.save(update_fields=["status","approved_by"])
    case.member.status = "retired"
    case.member.save(update_fields=["status"])
    AuditLog.objects.create(user=user, action="approve", module="pensions", record_reference=case.reference, description="Retirement case approved.")
    return case

def calculate_gratuity(case):
    """calculate gratuity."""
    case.amount = case.qualifying_salary * case.service_years * case.gratuity_rate
    case.save(update_fields=["amount"])
    return case

@transaction.atomic
def post_contribution(record):
    """post contribution."""
    record = type(record).objects.select_for_update().select_related("member").get(pk=record.pk)
    if record.posted:
        return record
    member = type(record.member).objects.select_for_update().get(pk=record.member_id)
    member.employee_contributions += record.employee_amount
    member.employer_contributions += record.employer_amount
    member.pensionable_salary = record.pensionable_earnings
    member.save(update_fields=["employee_contributions","employer_contributions","pensionable_salary"])
    record.posted = True
    record.save(update_fields=["posted"])
    return record

def calculate_pension_payroll(run):
    """calculate pension payroll."""
    from .models import PensionPayrollEntry, PensionMember
    run.entries.all().delete()
    gross = deductions = Decimal("0.00")
    for member in PensionMember.objects.filter(status="retired"):
        case = member.retirement_cases.filter(status="approved").order_by("-retirement_date").first()
        if not case:
            continue
        g = case.monthly_pension
        d = member.pension_deductions.filter(active=True).aggregate(v=Sum("amount"))["v"] or Decimal("0.00")
        n = max(g - d, Decimal("0.00"))
        PensionPayrollEntry.objects.create(
            payroll_run=run, member=member,
            gross_amount=g, deduction_amount=d, net_amount=n
        )
        gross += g; deductions += d
    run.gross_pension = gross
    run.deductions = deductions
    run.net_pension = gross - deductions
    run.status = "calculated"
    run.save(update_fields=["gross_pension","deductions","net_pension","status"])
    return run

@transaction.atomic
def approve_pension_payroll(run, user):
    """approve pension payroll."""
    run = type(run).objects.select_for_update().get(pk=run.pk)
    if run.status == "approved":
        return run
    if run.prepared_by_id == user.id and not getattr(user, "is_superuser", False):
        raise ValueError("Pension payroll preparer cannot approve own payroll.")
    if run.status == "draft":
        calculate_pension_payroll(run)
    if run.status != "calculated":
        raise ValueError("Pension payroll must be calculated before approval.")
    run.status = "approved"
    run.approved_by = user
    run.save(update_fields=["status","approved_by"])
    return run

@transaction.atomic
def create_payment_batch(run, bank_account, user):
    """create payment batch."""
    from .models import PensionPaymentBatch
    run = type(run).objects.select_for_update().get(pk=run.pk)
    if run.status != "approved":
        raise ValueError("Pension payroll must be approved before payment batch creation.")
    existing = PensionPaymentBatch.objects.filter(payroll_run=run).order_by("-id").first()
    if existing:
        return existing
    return PensionPaymentBatch.objects.create(
        reference=_seq("PPB"),
        payroll_run=run,
        bank_account=bank_account,
        total_amount=run.net_pension,
        created_by=user,
    )
