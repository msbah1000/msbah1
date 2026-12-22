"""Module: services.
"""
from internal_controls.services import enforce_sod
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum, Q
from django.utils import timezone
from audit.models import AuditLog
from .models import JournalEntry, JournalLine, PostingConfiguration, AccountingPeriod

def next_journal_reference():
    """next journal reference."""
    year=timezone.now().year
    last=JournalEntry.objects.filter(reference__startswith=f"JV-{year}-").order_by("-id").first()
    n=(last.id+1) if last else 1
    return f"JV-{year}-{n:07d}"

def get_open_period(date, fiscal_year=None):
    """get open period."""
    qs=AccountingPeriod.objects.filter(start_date__lte=date,end_date__gte=date,is_open=True)
    if fiscal_year is not None:
        qs=qs.filter(fiscal_year=fiscal_year)
    return qs.order_by("period_no").first()

def get_posting_configuration(organization):
    """get posting configuration."""
    cfg=PostingConfiguration.objects.filter(organization=organization,active=True).first()
    if not cfg:
        cfg=PostingConfiguration.objects.filter(organization__isnull=True,active=True).first()
    if not cfg:
        raise ValueError("No active General Ledger posting configuration exists for this MDA or Government default.")
    return cfg

@transaction.atomic
def create_source_journal(*, organization, date, description, source_module, source_reference, user, lines, auto_post=True):
    """create source journal."""
    existing=JournalEntry.objects.filter(
        source_module=source_module,source_reference=source_reference,
        organization=organization
    ).exclude(status__in=["cancelled","reversed"]).first()
    if existing:
        return existing

    period=get_open_period(date)
    if not period:
        raise ValueError("No open accounting period exists for the transaction date.")

    journal=JournalEntry.objects.create(
        reference=next_journal_reference(),date=date,period=period,
        description=description,organization=organization,
        source_module=source_module,source_reference=source_reference,
        status="approved" if auto_post else "draft",
        created_by=user,approved_by=user if auto_post else None,
        approved_at=timezone.now() if auto_post else None,
    )
    for line in lines:
        jl=JournalLine(journal=journal,**line)
        jl.full_clean()
        jl.save()

    if not journal.is_balanced:
        raise ValueError(
            f"Journal is not balanced. Debit={journal.total_debit}; Credit={journal.total_credit}."
        )
    if auto_post:
        post_journal(journal,user)
    return journal

@transaction.atomic
def submit_journal(journal,user):
    """submit journal."""
    journal = JournalEntry.objects.select_for_update().get(pk=journal.pk)
    if journal.status!="draft":
        raise ValueError("Only draft journals can be submitted.")
    if not journal.is_balanced:
        raise ValueError("Journal must balance before submission.")
    journal.status="submitted"
    journal.save(update_fields=["status"])

@transaction.atomic
def approve_journal(journal,user):
    """approve journal."""
    journal = JournalEntry.objects.select_for_update().get(pk=journal.pk)
    if journal.status!="submitted":
        raise ValueError("Journal must be submitted before approval.")
    enforce_sod(
        module="ledger", transaction_type="journal",
        role_users={"preparer": journal.created_by, "approver": user},
    )
    journal.status="approved"; journal.approved_by=user; journal.approved_at=timezone.now()
    journal.save(update_fields=["status","approved_by","approved_at"])

@transaction.atomic
def post_journal(journal,user):
    """post journal."""
    journal = JournalEntry.objects.select_for_update().get(pk=journal.pk)
    if journal.status not in {"approved","posted"}:
        raise ValueError("Journal must be approved before posting.")
    if journal.status=="posted":
        return journal
    if journal.approved_by_id:
        # System-generated source journals may be approved+posted in one controlled step.
        if not journal.source_module:
            enforce_sod(
                module="ledger", transaction_type="journal",
                role_users={"approver": journal.approved_by, "poster": user},
            )
    if not journal.period.is_open:
        raise ValueError("Accounting period is closed.")
    if not journal.is_balanced:
        raise ValueError("Unbalanced journal cannot be posted.")
    journal.status="posted"; journal.posted_by=user; journal.posted_at=timezone.now()
    journal.save(update_fields=["status","posted_by","posted_at"])
    AuditLog.objects.create(
        user=user,action="post",module="ledger",
        record_reference=journal.reference,
        description=f"Journal posted: {journal.description}"
    )
    return journal

@transaction.atomic
def reverse_journal(journal,user,reason):
    """reverse journal."""
    journal = JournalEntry.objects.select_for_update().get(pk=journal.pk)
    if journal.status!="posted":
        raise ValueError("Only posted journals can be reversed.")
    if hasattr(journal,"reversal_entry") and journal.reversal_entry_id:
        return journal.reversal_entry
    period=get_open_period(timezone.localdate())
    if not period:
        raise ValueError("No open accounting period for reversal.")
    rev=JournalEntry.objects.create(
        reference=next_journal_reference(),date=timezone.localdate(),period=period,
        description=f"REVERSAL: {journal.description}",organization=journal.organization,
        status="approved",source_module="ledger_reversal",
        source_reference=journal.reference,created_by=user,approved_by=user,
        approved_at=timezone.now(),reversal_of=journal,reversal_reason=reason,
    )
    for line in journal.lines.all():
        JournalLine.objects.create(
            journal=rev,account=line.account,description=f"Reversal of {line.description}",
            debit=line.credit,credit=line.debit,
            fund=line.fund,programme=line.programme,project=line.project,
            function=line.function,economic=line.economic,
            funding_source=line.funding_source,location=line.location,
            cost_centre=line.cost_centre,counterparty=line.counterparty
        )
    post_journal(rev,user)
    journal.status="reversed"; journal.reversed_by=user; journal.reversal_reason=reason
    journal.save(update_fields=["status","reversed_by","reversal_reason"])
    return rev

def trial_balance_queryset(organization=None,period=None):
    """trial balance queryset."""
    lines=JournalLine.objects.filter(journal__status="posted")
    if organization is not None:
        lines=lines.filter(journal__organization=organization)
    if period is not None:
        lines=lines.filter(journal__period=period)
    return lines.values(
        "account_id","account__code","account__name","account__account_type"
    ).annotate(
        debit_total=Sum("debit"),credit_total=Sum("credit")
    ).order_by("account__code")


def dimensional_balance_queryset(*, organization=None, dimension="fund"):
    """dimensional balance queryset."""
    allowed={
        "fund","programme","project","function","economic",
        "funding_source","location","cost_centre","counterparty"
    }
    if dimension not in allowed:
        raise ValueError("Unsupported accounting dimension.")
    lines=JournalLine.objects.filter(journal__status="posted")
    if organization is not None:
        lines=lines.filter(journal__organization=organization)
    return lines.values(
        f"{dimension}_id",
        f"{dimension}__code",
        f"{dimension}__name",
    ).annotate(
        debit_total=Sum("debit"),
        credit_total=Sum("credit"),
    ).order_by(f"{dimension}__code")
