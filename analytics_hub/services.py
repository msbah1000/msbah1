"""Module: services.
"""
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from core.sequences import next_reference
from ledger.models import JournalLine
from .models import AnalyticsSnapshot,FiscalDataMart,KPIModel,KPIResult

def _code(obj):
    """code."""
    return obj.code if obj else ""

@transaction.atomic
def build_fiscal_snapshot(*,fiscal_year,organization=None,user=None,snapshot_type="monthly"):
    """build fiscal snapshot."""
    snapshot=AnalyticsSnapshot.objects.create(
        reference=next_reference("BI",fiscal_year=fiscal_year),
        snapshot_type=snapshot_type,snapshot_date=timezone.localdate(),
        fiscal_year=fiscal_year,organization=organization,generated_by=user,payload={}
    )
    lines=JournalLine.objects.filter(
        journal__status="posted",journal__period__fiscal_year=fiscal_year
    ).select_related("journal__organization","account","fund","programme","project","function","economic","funding_source","location","cost_centre","counterparty")
    if organization is not None:
        lines=lines.filter(journal__organization=organization)
    for line in lines.iterator():
        FiscalDataMart.objects.create(
            snapshot=snapshot,organization=line.journal.organization,
            account_code=line.account.code,fund_code=_code(line.fund),
            programme_code=_code(line.programme),project_code=_code(line.project),
            function_code=_code(line.function),economic_code=_code(line.economic),
            funding_source_code=_code(line.funding_source),location_code=_code(line.location),
            cost_centre_code=_code(line.cost_centre),counterparty_code=_code(line.counterparty),
            debit=line.debit,credit=line.credit,balance=line.debit-line.credit
        )
    compute_core_kpis(snapshot)
    return snapshot

def compute_core_kpis(snapshot):
    """compute core kpis."""
    rows=snapshot.fiscal_rows
    debit=rows.aggregate(v=Sum("debit"))["v"] or Decimal("0")
    credit=rows.aggregate(v=Sum("credit"))["v"] or Decimal("0")
    for code,value in {"GL-DEBIT":debit,"GL-CREDIT":credit,"GL-DIFFERENCE":debit-credit}.items():
        kpi=KPIModel.objects.filter(code=code,active=True).first()
        if kpi:
            KPIResult.objects.update_or_create(snapshot=snapshot,kpi=kpi,defaults={"value":value})

def executive_summary(snapshot):
    """executive summary."""
    rows=snapshot.fiscal_rows
    return {
        "total_debit":rows.aggregate(v=Sum("debit"))["v"] or Decimal("0"),
        "total_credit":rows.aggregate(v=Sum("credit"))["v"] or Decimal("0"),
        "organizations":rows.values("organization_id").distinct().count(),
        "accounts":rows.values("account_code").distinct().count(),
    }
