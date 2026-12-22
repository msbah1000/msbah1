"""Module: services.
"""
from collections import defaultdict
from decimal import Decimal
from django.db.models import Sum
from coa.models import Account
from ledger.models import JournalLine, JournalEntry
from budget.models import BudgetLine
from treasury.models import GovernmentBankAccount
from revenue.models import RevenueAssessment, RevenueCollection
from payroll.models import PayrollRun
from assets.models import Asset, StockBalance
from projects.models import Project
from debt.models import LoanAgreement
from advances.models import StaffAdvance

ZERO = Decimal("0.00")

def trial_balance(fiscal_year=None, organization=None):
    """trial balance."""
    lines = JournalLine.objects.select_related("journal","account")
    if fiscal_year:
        lines = lines.filter(journal__period__fiscal_year=fiscal_year, journal__status="posted")
    else:
        lines = lines.filter(journal__status="posted")
    if organization:
        lines = lines.filter(journal__organization=organization)

    rows = []
    for account in Account.objects.filter(active=True).order_by("code"):
        qs = lines.filter(account=account)
        debit = qs.aggregate(v=Sum("debit"))["v"] or ZERO
        credit = qs.aggregate(v=Sum("credit"))["v"] or ZERO
        balance = debit - credit
        if debit or credit:
            rows.append({
                "code": account.code,
                "name": account.name,
                "type": account.get_account_type_display(),
                "debit": debit,
                "credit": credit,
                "balance": balance,
            })
    return rows

def statement_of_financial_performance(fiscal_year=None, organization=None):
    """statement of financial performance."""
    rows = trial_balance(fiscal_year, organization)
    revenue = ZERO
    expense = ZERO
    for row in rows:
        if row["type"] == "Revenue":
            revenue += row["credit"] - row["debit"]
        elif row["type"] == "Expense":
            expense += row["debit"] - row["credit"]
    return {
        "revenue": revenue,
        "expense": expense,
        "surplus_deficit": revenue - expense,
    }

def statement_of_financial_position(fiscal_year=None, organization=None):
    """statement of financial position."""
    rows = trial_balance(fiscal_year, organization)
    assets = liabilities = equity = ZERO
    for row in rows:
        if row["type"] == "Asset":
            assets += row["debit"] - row["credit"]
        elif row["type"] == "Liability":
            liabilities += row["credit"] - row["debit"]
        elif row["type"] == "Equity / Net Assets":
            # Exclude P&L Summary (temporary nominal account) from balance sheet equity
            if row["code"] == "3900":
                continue
            equity += row["credit"] - row["debit"]

    performance = statement_of_financial_performance(fiscal_year, organization)

    closed_journals = JournalEntry.objects.filter(status="posted")
    if fiscal_year:
        closed_journals = closed_journals.filter(
            period__fiscal_year=fiscal_year,
            source_module="year_end_close",
        )
    if organization:
        closed_journals = closed_journals.filter(organization=organization)

    if not closed_journals.exists():
        equity += performance["surplus_deficit"]

    net_assets = assets - liabilities
    return {
        "assets": assets,
        "liabilities": liabilities,
        "equity": equity,
        "net_assets": net_assets,
    }

def budget_execution(fiscal_year=None, organization=None):
    """budget execution."""
    qs = BudgetLine.objects.all()
    if fiscal_year:
        qs = qs.filter(version__fiscal_year=fiscal_year)
    if organization:
        qs = qs.filter(organization=organization)

    rows = []
    totals = {"approved":ZERO,"revised":ZERO,"committed":ZERO,"actual":ZERO,"available":ZERO}
    for line in qs.select_related("organization","account","version"):
        approved = getattr(line, "approved_amount", ZERO) or ZERO
        revised = getattr(line, "revised_budget", approved)
        if callable(revised):
            revised = revised()
        committed = getattr(line, "committed_amount", ZERO)
        if callable(committed):
            committed = committed()
        actual = getattr(line, "actual_amount", ZERO)
        if callable(actual):
            actual = actual()
        available = Decimal(revised or 0) - Decimal(committed or 0) - Decimal(actual or 0)
        rows.append({
            "organization": line.organization,
            "account": line.account,
            "approved": approved,
            "revised": revised,
            "committed": committed,
            "actual": actual,
            "available": available,
        })
        totals["approved"] += Decimal(approved or 0)
        totals["revised"] += Decimal(revised or 0)
        totals["committed"] += Decimal(committed or 0)
        totals["actual"] += Decimal(actual or 0)
        totals["available"] += Decimal(available or 0)
    return rows, totals

def treasury_cash_position():
    """treasury cash position."""
    accounts = GovernmentBankAccount.objects.filter(status="active")
    rows = [{
        "account": x,
        "currency": x.currency,
        "balance": x.current_balance,
        "type": x.get_account_type_display(),
    } for x in accounts]
    total = sum((x.current_balance for x in accounts if x.currency == "GMD"), ZERO)
    return rows, total

def revenue_summary(fiscal_year=None, organization=None):
    """revenue summary."""
    assessments = RevenueAssessment.objects.all()
    collections = RevenueCollection.objects.all()
    if fiscal_year:
        assessments = assessments.filter(fiscal_year=fiscal_year)
        collections = collections.filter(assessment__fiscal_year=fiscal_year)
    if organization:
        assessments = assessments.filter(organization=organization)
        collections = collections.filter(assessment__organization=organization)
    assessed = assessments.aggregate(v=Sum("amount_due"))["v"] or ZERO
    collected = collections.aggregate(v=Sum("amount"))["v"] or ZERO
    return {
        "assessed": assessed,
        "collected": collected,
        "outstanding": assessed - collected,
        "collection_rate": (collected / assessed * 100) if assessed else ZERO,
    }

def payroll_summary(fiscal_year=None, organization=None):
    """payroll summary."""
    qs = PayrollRun.objects.all()
    if fiscal_year:
        qs = qs.filter(fiscal_year=fiscal_year)
    if organization:
        qs = qs.filter(organization=organization)
    return {
        "gross": qs.aggregate(v=Sum("gross_total"))["v"] or ZERO,
        "deductions": qs.aggregate(v=Sum("deduction_total"))["v"] or ZERO,
        "net": qs.aggregate(v=Sum("net_total"))["v"] or ZERO,
        "runs": qs.count(),
    }

def asset_summary(organization=None):
    """asset summary."""
    assets = Asset.objects.all()
    if organization:
        assets = assets.filter(organization=organization)
    acquisition = assets.aggregate(v=Sum("acquisition_cost"))["v"] or ZERO
    depreciation = assets.aggregate(v=Sum("accumulated_depreciation"))["v"] or ZERO
    return {
        "asset_count": assets.count(),
        "acquisition": acquisition,
        "depreciation": depreciation,
        "nbv": acquisition - depreciation,
        "inventory_value": sum((x.stock_value for x in StockBalance.objects.all()), ZERO),
    }

def project_summary(organization=None):
    """project summary."""
    qs = Project.objects.all()
    if organization:
        qs = qs.filter(organization=organization)
    return {
        "projects": qs.count(),
        "approved_budget": sum((x.approved_budget for x in qs), ZERO),
        "disbursed": sum((x.disbursed_total for x in qs), ZERO),
        "expenditure": sum((x.expenditure_total for x in qs), ZERO),
    }

def debt_summary():
    """debt summary."""
    qs = LoanAgreement.objects.all()
    return {
        "loans": qs.count(),
        "principal": qs.aggregate(v=Sum("principal_amount"))["v"] or ZERO,
        "disbursed": sum((x.disbursed_total for x in qs), ZERO),
        "outstanding": sum((x.outstanding_principal for x in qs), ZERO),
    }

def advances_summary(organization=None):
    """advances summary."""
    qs = StaffAdvance.objects.all()
    if organization:
        qs = qs.filter(organization=organization)
    return {
        "count": qs.count(),
        "paid": qs.aggregate(v=Sum("amount_paid"))["v"] or ZERO,
        "retired": qs.aggregate(v=Sum("amount_retired"))["v"] or ZERO,
        "outstanding": sum((x.outstanding_balance for x in qs), ZERO),
        "overdue": qs.filter(status="overdue").count(),
    }

def imported_budget_actuals_summary(fiscal_year=None, organization=None):
    """imported budget actuals summary."""
    # Import maps external/source rows into internal models with normalization.
    from budget.models import BudgetActual
    qs = BudgetActual.objects.all()
    if fiscal_year:
        qs = qs.filter(fiscal_year=fiscal_year)
    if organization:
        qs = qs.filter(organization=organization)
    totals = {}
    for row in qs.values('transaction_type').annotate(total=Sum('amount')):
        totals[row['transaction_type']] = row['total'] or ZERO
    return {
        'gexp': totals.get('GEXP', ZERO),
        'reve': totals.get('REVE', ZERO),
        'accy': totals.get('ACCY', ZERO),
        'total': sum(totals.values(), ZERO),
        'count': qs.count(),
    }

def imported_warrant_releases_summary(fiscal_year=None, organization=None):
    """imported warrant releases summary."""
    # Release executes the financial action (e.g. cash/budget effect) after checks.
    from budget.models import WarrantRelease
    qs = WarrantRelease.objects.all()
    if fiscal_year:
        qs = qs.filter(fiscal_year=fiscal_year)
    if organization:
        qs = qs.filter(organization=organization)
    agg = qs.aggregate(total=Sum('amount'), available=Sum('funds_available'), balance=Sum('release_balance'))
    return {
        'total': agg['total'] or ZERO,
        'available': agg['available'] or ZERO,
        'balance': agg['balance'] or ZERO,
        'count': qs.count(),
    }

def executive_snapshot(fiscal_year=None, organization=None):
    """executive snapshot."""
    perf = statement_of_financial_performance(fiscal_year, organization)
    pos = statement_of_financial_position(fiscal_year, organization)
    _, budget_totals = budget_execution(fiscal_year, organization)
    _, cash_total = treasury_cash_position()
    rev = revenue_summary(fiscal_year, organization)
    pay = payroll_summary(fiscal_year, organization)
    aset = asset_summary(organization)
    proj = project_summary(organization)
    debt = debt_summary()
    adv = advances_summary(organization)

    return {
        "performance": perf,
        "position": pos,
        "budget": budget_totals,
        "cash_total": cash_total,
        "revenue": rev,
        "payroll": pay,
        "assets": aset,
        "projects": proj,
        "debt": debt,
        "advances": adv,
        "imported_actuals": imported_budget_actuals_summary(fiscal_year, organization),
        "imported_releases": imported_warrant_releases_summary(fiscal_year, organization),
    }


# --- Phase 33 statutory reporting / consolidation ---
from django.db import transaction
from django.utils import timezone
from core.sequences import next_reference
from .models import FinancialStatementLine, InterEntityTransaction, ConsolidationRun, ConsolidationAdjustment


def mapped_financial_statement(statement_type, fiscal_year=None, organization=None, organizations=None, period=None, adjustments=None):
    """mapped financial statement."""
    lines=JournalLine.objects.filter(journal__status='posted').select_related('journal','account')
    if fiscal_year: lines=lines.filter(journal__period__fiscal_year=fiscal_year)
    if period: lines=lines.filter(journal__period=period)
    if organization: lines=lines.filter(journal__organization=organization)
    if organizations is not None: lines=lines.filter(journal__organization__in=organizations)
    result=[]
    for fsline in FinancialStatementLine.objects.filter(statement_type=statement_type,active=True).prefetch_related('account_maps__account'):
        accounts=[m.account_id for m in fsline.account_maps.all() if m.include]
        debit=lines.filter(account_id__in=accounts).aggregate(v=Sum('debit'))['v'] or ZERO
        credit=lines.filter(account_id__in=accounts).aggregate(v=Sum('credit'))['v'] or ZERO
        balance=(debit-credit)*fsline.sign
        if adjustments:
            adj=adjustments.filter(account_id__in=accounts).aggregate(d=Sum('debit'),c=Sum('credit'))
            balance += ((adj['d'] or ZERO)-(adj['c'] or ZERO))*fsline.sign
        result.append({'line':fsline,'debit':debit,'credit':credit,'amount':balance})
    return result


def detect_inter_entity_transactions(fiscal_year, period=None):
    """detect inter entity transactions."""
    # Counterparty dimension code should contain/identify a BE code for automatic discovery.
    qs=JournalLine.objects.filter(journal__status='posted',journal__period__fiscal_year=fiscal_year,counterparty__isnull=False).select_related('journal','account','counterparty','journal__organization')
    if period: qs=qs.filter(journal__period=period)
    created=0
    from organizations.models import OrganizationUnit
    for line in qs:
        code=(line.counterparty.code or '').replace('BE','').strip()
        cp=OrganizationUnit.objects.filter(be_code=code).first()
        if not cp or cp.pk==line.journal.organization_id: continue
        ref=f'IE-{line.journal.reference}-{line.pk}'
        _,was=InterEntityTransaction.objects.get_or_create(reference=ref,defaults={
            'fiscal_year':fiscal_year,'period':line.journal.period,'source_organization':line.journal.organization,
            'counterparty_organization':cp,'source_journal':line.journal,'source_account':line.account,
            'debit':line.debit,'credit':line.credit,
        })
        created += int(was)
    return created


def auto_match_inter_entity(fiscal_year, period=None, tolerance=Decimal('0.01')):
    """auto match inter entity."""
    # Matching links related records using keys/tolerance rules.
    qs=InterEntityTransaction.objects.filter(fiscal_year=fiscal_year,status='unmatched')
    if period: qs=qs.filter(period=period)
    matched=0
    for tx in qs.order_by('id'):
        if tx.status!='unmatched': continue
        amount=tx.debit or tx.credit
        candidate=qs.filter(
            source_organization=tx.counterparty_organization,
            counterparty_organization=tx.source_organization,
            status='unmatched'
        ).exclude(pk=tx.pk).first()
        if candidate:
            other=candidate.debit or candidate.credit
            if abs(amount-other)<=tolerance:
                tx.status='matched';candidate.status='matched'
                tx.matched_transaction=candidate
                tx.save(update_fields=['status','matched_transaction'])
                candidate.status='matched';candidate.save(update_fields=['status'])
                matched+=1
    return matched


@transaction.atomic
def prepare_consolidation(run,user):
    """prepare consolidation."""
    if run.status!='draft': raise ValueError('Only draft consolidations can be prepared.')
    orgs=list(run.group.organizations.all())
    detect_inter_entity_transactions(run.fiscal_year,run.period)
    auto_match_inter_entity(run.fiscal_year,run.period)
    # Build elimination adjustments for matched pairs once.
    txs=InterEntityTransaction.objects.filter(fiscal_year=run.fiscal_year,status='matched',source_organization__in=orgs)
    if run.period: txs=txs.filter(period=run.period)
    for tx in txs:
        if tx.pk > (tx.matched_transaction_id or tx.pk): continue
        if run.adjustments.filter(source_reference=tx.reference).exists(): continue
        # Reverse each side's source balance at consolidation level.
        ConsolidationAdjustment.objects.create(run=run,adjustment_type='elimination',description=f'Eliminate {tx.reference}',organization=tx.source_organization,account=tx.source_account,debit=tx.credit,credit=tx.debit,source_reference=tx.reference,created_by=user)
        other=tx.matched_transaction
        if other:
            ConsolidationAdjustment.objects.create(run=run,adjustment_type='elimination',description=f'Eliminate {other.reference}',organization=other.source_organization,account=other.source_account,debit=other.credit,credit=other.debit,source_reference=other.reference,created_by=user)
        tx.status='eliminated';tx.save(update_fields=['status'])
        if other: other.status='eliminated';other.save(update_fields=['status'])
    run.status='prepared';run.save(update_fields=['status'])
    return run


def consolidated_trial_balance(run):
    """consolidated trial balance."""
    orgs=run.group.organizations.all()
    lines=JournalLine.objects.filter(journal__status='posted',journal__organization__in=orgs,journal__period__fiscal_year=run.fiscal_year)
    if run.period: lines=lines.filter(journal__period=run.period)
    result=[]
    for account in Account.objects.filter(active=True).order_by('code'):
        debit=lines.filter(account=account).aggregate(v=Sum('debit'))['v'] or ZERO
        credit=lines.filter(account=account).aggregate(v=Sum('credit'))['v'] or ZERO
        adj=run.adjustments.filter(account=account).aggregate(d=Sum('debit'),c=Sum('credit'))
        adjd=adj['d'] or ZERO; adjc=adj['c'] or ZERO
        final_debit=debit+adjd; final_credit=credit+adjc
        if final_debit or final_credit:
            result.append({'account':account,'debit':debit,'credit':credit,'adjustment_debit':adjd,'adjustment_credit':adjc,'consolidated_debit':final_debit,'consolidated_credit':final_credit,'balance':final_debit-final_credit})
    return result


def consolidated_financial_statement(run, statement_type):
    """consolidated financial statement."""
    return mapped_financial_statement(statement_type, fiscal_year=run.fiscal_year, organizations=run.group.organizations.all(), period=run.period, adjustments=run.adjustments.all())


def budget_vs_actual_statutory(fiscal_year, organization=None):
    """budget vs actual statutory."""
    rows,totals=budget_execution(fiscal_year,organization)
    for row in rows:
        revised=Decimal(row['revised'] or 0); actual=Decimal(row['actual'] or 0)
        row['variance']=revised-actual
        row['execution_percent']=(actual/revised*100) if revised else ZERO
    totals['variance']=Decimal(totals['revised'] or 0)-Decimal(totals['actual'] or 0)
    totals['execution_percent']=(Decimal(totals['actual'] or 0)/Decimal(totals['revised'] or 0)*100) if totals['revised'] else ZERO
    return rows,totals


@transaction.atomic
def review_consolidation(run,user):
    """review consolidation."""
    if run.status!='prepared': raise ValueError('Only prepared consolidations can be reviewed.')
    if run.prepared_by_id==user.id: raise ValueError('Consolidation preparer cannot review the same run.')
    total=run.adjustments.aggregate(d=Sum('debit'),c=Sum('credit'))
    if (total['d'] or ZERO)!=(total['c'] or ZERO): raise ValueError('Consolidation adjustments are not balanced.')
    run.status='reviewed';run.reviewed_by=user;run.reviewed_at=timezone.now();run.save(update_fields=['status','reviewed_by','reviewed_at']);return run

@transaction.atomic
def approve_consolidation(run,user):
    """approve consolidation."""
    # Approval step enforces status/permission/segregation rules before state change.
    run = type(run).objects.select_for_update().get(pk=run.pk)
    if run.status == 'approved':
        return run
    if run.status!='reviewed': raise ValueError('Consolidation must be independently reviewed first.')
    if user.id in {run.prepared_by_id,run.reviewed_by_id} and not getattr(user,'is_superuser',False): raise ValueError('Final consolidation approver must be independent of preparer and reviewer.')
    cert=getattr(run,'certification',None)
    if not cert or not cert.ready: raise ValueError('Consolidation certification checklist is incomplete.')
    run.status='approved';run.approved_by=user;run.approved_at=timezone.now();run.save(update_fields=['status','approved_by','approved_at']);return run
