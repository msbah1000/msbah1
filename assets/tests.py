"""Module: tests.
"""
from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear, AccountingPeriod
from coa.models import Account, ChartOfAccountsVersion
from assets.models import (
    AssetCategory, Asset, AssetTransfer, AssetMaintenance, AssetDepreciation,
    AssetDisposal, Store, InventoryItem, StockBalance, StockMovement,
    StockCount, StockCountLine,
)


class AssetsTest(TestCase):
    """AssetsTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("assetuser", "asset@test.gov.gm", "pass")
        self.org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        self.fy = FiscalYear.objects.create(
            name="2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            is_current=True, is_closed=False,
        )
        self.version = ChartOfAccountsVersion.objects.create(
            code="COA-2026", name="COA 2026", effective_from="2026-01-01", status="active",
        )
        self.asset_acct = Account.objects.create(
            code="2101", name="Fixed Assets", account_type="asset",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.dep_exp_acct = Account.objects.create(
            code="6102", name="Depreciation Expense", account_type="expense",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.accum_dep_acct = Account.objects.create(
            code="2102", name="Accumulated Depreciation", account_type="asset",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.category = AssetCategory.objects.create(
            code="VEH", name="Vehicles", useful_life_years=5,
            depreciation_method="straight_line",
            asset_account=self.asset_acct,
            depreciation_expense_account=self.dep_exp_acct,
            accumulated_depreciation_account=self.accum_dep_acct,
        )

    def test_category_create(self):
        """Test: category create."""
        self.assertEqual(self.category.code, "VEH")
        self.assertEqual(self.category.useful_life_years, 5)

    def test_asset_create(self):
        """Test: asset create."""
        asset = Asset.objects.create(
            asset_tag="AST-001", description="Toyota Hilux",
            category=self.category, organization=self.org,
            acquisition_date=date(2026, 2, 1), acquisition_cost=Decimal("3000000.00"),
            residual_value=Decimal("300000.00"), funding_source="GoG",
            created_by=self.user,
        )
        self.assertEqual(asset.asset_tag, "AST-001")
        self.assertEqual(asset.net_book_value, Decimal("3000000.00"))

    def test_asset_negative_cost_rejected(self):
        """Test: asset negative cost rejected."""
        with self.assertRaises(ValidationError):
            Asset(
                asset_tag="AST-002", description="Bad Asset",
                category=self.category, organization=self.org,
                acquisition_date=date(2026, 2, 1), acquisition_cost=Decimal("-100.00"),
                created_by=self.user,
            ).full_clean()

    def test_asset_residual_exceeds_cost_rejected(self):
        """Test: asset residual exceeds cost rejected."""
        with self.assertRaises(ValidationError):
            Asset(
                asset_tag="AST-003", description="Bad Asset",
                category=self.category, organization=self.org,
                acquisition_date=date(2026, 2, 1), acquisition_cost=Decimal("1000.00"),
                residual_value=Decimal("2000.00"), created_by=self.user,
            ).full_clean()

    def test_asset_tag_unique(self):
        """Test: asset tag unique."""
        Asset.objects.create(
            asset_tag="AST-004", description="Dup Asset",
            category=self.category, organization=self.org,
            acquisition_date=date(2026, 2, 1), acquisition_cost=Decimal("1000.00"),
            created_by=self.user,
        )
        with self.assertRaises(Exception):
            Asset.objects.create(
                asset_tag="AST-004", description="Dup Asset 2",
                category=self.category, organization=self.org,
                acquisition_date=date(2026, 2, 1), acquisition_cost=Decimal("1000.00"),
                created_by=self.user,
            )

    def test_asset_transfer_same_location_rejected(self):
        """Test: asset transfer same location rejected."""
        asset = Asset.objects.create(
            asset_tag="AST-005", description="Transfer Asset",
            category=self.category, organization=self.org,
            acquisition_date=date(2026, 2, 1), acquisition_cost=Decimal("1000.00"),
            created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            AssetTransfer(
                reference="TR-001", asset=asset,
                from_organization=self.org, to_organization=self.org,
                from_location="Office A", to_location="Office A",
                reason="Test", requested_by=self.user,
            ).full_clean()

    def test_asset_maintenance_create(self):
        """Test: asset maintenance create."""
        asset = Asset.objects.create(
            asset_tag="AST-006", description="Maint Asset",
            category=self.category, organization=self.org,
            acquisition_date=date(2026, 2, 1), acquisition_cost=Decimal("1000.00"),
            created_by=self.user,
        )
        maint = AssetMaintenance.objects.create(
            reference="MAINT-001", asset=asset,
            maintenance_date=date(2026, 3, 1), provider="Auto Shop",
            description="Oil change", cost=Decimal("5000.00"),
            recorded_by=self.user,
        )
        self.assertEqual(maint.cost, Decimal("5000.00"))

    def test_asset_depreciation_create(self):
        """Test: asset depreciation create."""
        asset = Asset.objects.create(
            asset_tag="AST-007", description="Dep Asset",
            category=self.category, organization=self.org,
            acquisition_date=date(2026, 2, 1), acquisition_cost=Decimal("1000.00"),
            created_by=self.user,
        )
        dep = AssetDepreciation.objects.create(
            reference="DEP-001", asset=asset,
            fiscal_year=self.fy, amount=Decimal("1000.00"),
            processed_by=self.user,
            period=AccountingPeriod.objects.create(
                fiscal_year=self.fy, period_no=1, name="January 2026",
                start_date=date(2026, 1, 1), end_date=date(2026, 1, 31),
            ),
        )
        self.assertEqual(dep.amount, Decimal("1000.00"))

    def test_asset_disposal_create(self):
        """Test: asset disposal create."""
        asset = Asset.objects.create(
            asset_tag="AST-008", description="Disp Asset",
            category=self.category, organization=self.org,
            acquisition_date=date(2026, 2, 1), acquisition_cost=Decimal("1000.00"),
            created_by=self.user,
        )
        disp = AssetDisposal.objects.create(
            reference="DISP-001", asset=asset,
            disposal_date=date(2026, 4, 1), disposal_method="scrap",
            reason="Obsolete", requested_by=self.user,
        )
        self.assertEqual(disp.disposal_method, "scrap")

    def test_store_create(self):
        """Test: store create."""
        store = Store.objects.create(
            code="STR-001", name="Main Store", organization=self.org,
            location="Warehouse A", active=True,
        )
        self.assertEqual(store.code, "STR-001")

    def test_inventory_item_create(self):
        """Test: inventory item create."""
        item = InventoryItem.objects.create(
            code="ITEM-001", name="A4 Paper", unit="ream",
            inventory_account=self.asset_acct, expense_account=self.dep_exp_acct,
        )
        self.assertEqual(item.code, "ITEM-001")

    def test_stock_balance_value(self):
        """Test: stock balance value."""
        store = Store.objects.create(
            code="STR-002", name="Store B", organization=self.org,
        )
        item = InventoryItem.objects.create(
            code="ITEM-002", name="Pens", inventory_account=self.asset_acct,
            expense_account=self.dep_exp_acct,
        )
        bal = StockBalance.objects.create(
            store=store, item=item, quantity=Decimal("100"),
            average_unit_cost=Decimal("50.00"),
        )
        self.assertEqual(bal.stock_value, Decimal("5000.00"))

    def test_stock_movement_negative_quantity_rejected(self):
        """Test: stock movement negative quantity rejected."""
        store = Store.objects.create(
            code="STR-003", name="Store C", organization=self.org,
        )
        item = InventoryItem.objects.create(
            code="ITEM-003", name="Pencils", inventory_account=self.asset_acct,
            expense_account=self.dep_exp_acct,
        )
        with self.assertRaises(ValidationError):
            StockMovement(
                reference="SM-001", store=store, item=item,
                movement_type="issue", movement_date=date(2026, 2, 1),
                quantity=Decimal("-10"), processed_by=self.user,
            ).full_clean()

    def test_stock_count_line_variance(self):
        """Test: stock count line variance."""
        store = Store.objects.create(
            code="STR-004", name="Store D", organization=self.org,
        )
        item = InventoryItem.objects.create(
            code="ITEM-004", name="Staplers", inventory_account=self.asset_acct,
            expense_account=self.dep_exp_acct,
        )
        count = StockCount.objects.create(
            reference="SC-001", store=store, count_date=date(2026, 2, 1),
            created_by=self.user,
        )
        line = StockCountLine.objects.create(
            stock_count=count, item=item,
            system_quantity=Decimal("10"), counted_quantity=Decimal("12"),
        )
        self.assertEqual(line.variance, Decimal("2"))
