"""Module: services.
"""
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from audit.models import AuditLog
from ledger.models import JournalEntry, JournalLine
from .models import AssetDepreciation, StockBalance, StockMovement, StockCountLine

def _seq(prefix, fiscal_year=None):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix, fiscal_year=fiscal_year)


def next_asset_tag():
    """next asset tag."""
    from .models import Asset
    return f"AST-{timezone.now().year}-{Asset.objects.count()+1:06d}"

@transaction.atomic
def process_stock_movement(movement):
    """process stock movement."""
    balance, _ = StockBalance.objects.select_for_update().get_or_create(
        store=movement.store, item=movement.item,
        defaults={"quantity":0,"average_unit_cost":movement.unit_cost}
    )

    if movement.movement_type in {"receipt","transfer_in","adjustment_in"}:
        old_value = balance.quantity * balance.average_unit_cost
        incoming_value = movement.quantity * movement.unit_cost
        new_qty = balance.quantity + movement.quantity
        balance.average_unit_cost = (old_value + incoming_value) / new_qty if new_qty else Decimal("0.00")
        balance.quantity = new_qty
    else:
        if movement.quantity > balance.quantity:
            raise ValueError("Insufficient stock for this movement.")
        balance.quantity -= movement.quantity
    balance.save()
    movement.save()
    return balance

@transaction.atomic
def calculate_period_depreciation(asset, period, fiscal_year, user):
    """calculate period depreciation."""
    asset = type(asset).objects.select_for_update().select_related("category").get(pk=asset.pk)
    existing = AssetDepreciation.objects.filter(asset=asset, period=period, fiscal_year=fiscal_year).order_by("-id").first()
    if existing:
        return existing
    if asset.category.depreciation_method == "none":
        amount = Decimal("0.00")
    else:
        depreciable = asset.acquisition_cost - asset.residual_value
        annual = depreciable / Decimal(asset.category.useful_life_years)
        amount = annual / Decimal("12")
        if asset.accumulated_depreciation + amount > depreciable:
            amount = max(depreciable - asset.accumulated_depreciation, Decimal("0.00"))

    record = AssetDepreciation.objects.create(
        reference=_seq("DEPAS", fiscal_year),
        asset=asset, fiscal_year=fiscal_year, period=period,
        amount=amount, processed_by=user
    )
    asset.accumulated_depreciation += amount
    asset.save(update_fields=["accumulated_depreciation"])
    return record

@transaction.atomic
def post_depreciation(record, user):
    """post depreciation."""
    record = AssetDepreciation.objects.select_for_update().select_related("asset__category__depreciation_expense_account","asset__category__accumulated_depreciation_account","asset__organization","period","fiscal_year").get(pk=record.pk)
    if record.posted_to_ledger:
        return record.journal
    asset = record.asset
    journal = JournalEntry.objects.create(
        reference=_seq("JV", record.fiscal_year),
        date=record.period.end_date,
        period=record.period,
        description=f"Depreciation {asset.asset_tag}",
        organization=asset.organization,
        status="posted",
        source_module="assets",
        source_reference=record.reference,
        created_by=user,
        approved_by=user,
        posted_at=timezone.now(),
    )
    JournalLine.objects.create(
        journal=journal,
        account=asset.category.depreciation_expense_account,
        description=f"Depreciation expense {asset.asset_tag}",
        debit=record.amount, credit=0
    )
    JournalLine.objects.create(
        journal=journal,
        account=asset.category.accumulated_depreciation_account,
        description=f"Accumulated depreciation {asset.asset_tag}",
        debit=0, credit=record.amount
    )
    record.posted_to_ledger = True
    record.journal = journal
    record.save(update_fields=["posted_to_ledger","journal"])
    return journal

def build_stock_count_lines(stock_count):
    """build stock count lines."""
    stock_count.lines.all().delete()
    for bal in stock_count.store.balances.select_related("item"):
        StockCountLine.objects.create(
            stock_count=stock_count,
            item=bal.item,
            system_quantity=bal.quantity,
            counted_quantity=bal.quantity
        )
    stock_count.status = "counted"
    stock_count.save(update_fields=["status"])
