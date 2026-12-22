"""Module: services.
"""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from ledger.models import AccountingPeriod, JournalEntry
from .models import YearEndChecklist, PeriodCloseRecord, FiscalYearCloseRecord


def validate_period_close(period):
    """validate period close."""
    problems = []
    if JournalEntry.objects.filter(period=period).exclude(status="posted").exists():
        problems.append("Unposted journals exist for this accounting period.")
    return problems


@transaction.atomic
def final_close_period(period, user, approver=None, reason=""):
    """final close period."""
    problems = validate_period_close(period)
    if problems:
        raise ValidationError(problems)
    period.is_open = False
    period.save(update_fields=["is_open"])
    return PeriodCloseRecord.objects.create(
        period=period, action="final_close", reason=reason,
        performed_by=user, approved_by=approver
    )


@transaction.atomic
def reopen_period(period, user, approver, reason):
    """reopen period."""
    if not reason or not reason.strip():
        raise ValidationError("A reason is mandatory when reopening an accounting period.")
    if approver is None or approver.pk == user.pk:
        raise ValidationError("Period reopening requires an independent approver.")
    period.is_open = True
    period.save(update_fields=["is_open"])
    return PeriodCloseRecord.objects.create(
        period=period, action="reopen", reason=reason,
        performed_by=user, approved_by=approver
    )


def validate_fiscal_year_close(fiscal_year):
    """validate fiscal year close."""
    results = {}
    results["open_periods"] = AccountingPeriod.objects.filter(
        fiscal_year=fiscal_year, is_open=True
    ).count()
    results["unposted_journals"] = JournalEntry.objects.filter(
        period__fiscal_year=fiscal_year
    ).exclude(status="posted").count()
    results["incomplete_checklists"] = YearEndChecklist.objects.filter(
        fiscal_year=fiscal_year
    ).exclude(status="certified").count()
    results["passed"] = not any([
        results["open_periods"],
        results["unposted_journals"],
        results["incomplete_checklists"],
    ])
    return results


@transaction.atomic
def close_fiscal_year(fiscal_year, user, approver, reason=""):
    """close fiscal year."""
    if approver is None or approver.pk == user.pk:
        raise ValidationError("Fiscal year closure requires an independent approver.")
    results = validate_fiscal_year_close(fiscal_year)
    if not results["passed"]:
        raise ValidationError(f"Fiscal year cannot close: {results}")
    fiscal_year.is_closed = True
    fiscal_year.is_current = False
    fiscal_year.save(update_fields=["is_closed", "is_current"])
    return FiscalYearCloseRecord.objects.create(
        fiscal_year=fiscal_year, status="closed", reason=reason,
        validation_results=results, performed_by=user, approved_by=approver
    )


@transaction.atomic
def certify_checklist(checklist, reviewer, certifier):
    """certify checklist."""
    if reviewer.pk == checklist.prepared_by_id:
        raise ValidationError("Checklist reviewer must differ from preparer.")
    if certifier.pk in {checklist.prepared_by_id, reviewer.pk}:
        raise ValidationError("Checklist certifier must be independent.")
    if not checklist.complete():
        raise ValidationError("Year-end checklist is incomplete.")
    checklist.reviewed_by = reviewer
    checklist.certified_by = certifier
    checklist.certified_at = timezone.now()
    checklist.status = "certified"
    checklist.save()
    return checklist
