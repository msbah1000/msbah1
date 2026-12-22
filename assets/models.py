"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class AssetCategory(models.Model):
    """AssetCategory."""
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=150)
    useful_life_years = models.PositiveIntegerField(default=5)
    depreciation_method = models.CharField(max_length=30, choices=[
        ("straight_line","Straight Line"),
        ("none","No Depreciation"),
    ], default="straight_line")
    asset_account = models.ForeignKey("coa.Account", on_delete=models.PROTECT, related_name="asset_categories")
    depreciation_expense_account = models.ForeignKey("coa.Account", on_delete=models.PROTECT, related_name="depreciation_expense_categories")
    accumulated_depreciation_account = models.ForeignKey("coa.Account", on_delete=models.PROTECT, related_name="accumulated_depreciation_categories")
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class Asset(models.Model):
    """Asset."""
    STATUS = [
        ("active","Active"),
        ("in_maintenance","In Maintenance"),
        ("transferred","Transferred"),
        ("disposed","Disposed"),
        ("lost","Lost"),
        ("damaged","Damaged"),
    ]
    asset_tag = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=220)
    category = models.ForeignKey(AssetCategory, on_delete=models.PROTECT, related_name="assets")
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="assets")
    custodian_name = models.CharField(max_length=180, blank=True)
    location = models.CharField(max_length=180, blank=True)
    serial_number = models.CharField(max_length=120, blank=True)
    acquisition_date = models.DateField()
    acquisition_cost = models.DecimalField(max_digits=20, decimal_places=2)
    accumulated_depreciation = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    residual_value = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    funding_source = models.CharField(max_length=120, blank=True)
    supplier = models.ForeignKey("procurement.Supplier", on_delete=models.SET_NULL, null=True, blank=True, related_name="assets")
    purchase_order = models.ForeignKey("procurement.PurchaseOrder", on_delete=models.SET_NULL, null=True, blank=True, related_name="assets")
    status = models.CharField(max_length=30, choices=STATUS, default="active")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="assets_created")
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def net_book_value(self):
        """net book value."""
        return max(self.acquisition_cost - self.accumulated_depreciation, Decimal("0.00"))

    def clean(self):
        """clean."""
        if self.acquisition_cost < 0:
            raise ValidationError("Acquisition cost cannot be negative.")
        if self.residual_value < 0:
            raise ValidationError("Residual value cannot be negative.")
        if self.residual_value > self.acquisition_cost:
            raise ValidationError("Residual value cannot exceed acquisition cost.")

    def __str__(self):
        """str."""
        return f"{self.asset_tag} - {self.description}"

class AssetTransfer(models.Model):
    """AssetTransfer."""
    STATUS = [("draft","Draft"),("approved","Approved"),("completed","Completed"),("rejected","Rejected")]
    reference = models.CharField(max_length=50, unique=True)
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name="transfers")
    from_organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="asset_transfers_out")
    to_organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="asset_transfers_in")
    from_location = models.CharField(max_length=180, blank=True)
    to_location = models.CharField(max_length=180, blank=True)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="asset_transfer_requests")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="asset_transfers_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.from_organization_id == self.to_organization_id and self.from_location == self.to_location:
            raise ValidationError("Transfer destination must differ from current asset assignment.")

class AssetMaintenance(models.Model):
    """AssetMaintenance."""
    reference = models.CharField(max_length=50, unique=True)
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name="maintenance_records")
    maintenance_date = models.DateField()
    provider = models.CharField(max_length=180)
    description = models.TextField()
    cost = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    next_due_date = models.DateField(null=True, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

class AssetDepreciation(models.Model):
    """AssetDepreciation."""
    reference = models.CharField(max_length=50, unique=True)
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name="depreciation_records")
    fiscal_year = models.ForeignKey("ledger.FiscalYear", on_delete=models.PROTECT)
    period = models.ForeignKey("ledger.AccountingPeriod", on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    posted_to_ledger = models.BooleanField(default=False)
    journal = models.ForeignKey("ledger.JournalEntry", on_delete=models.SET_NULL, null=True, blank=True)
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        unique_together = ("asset","period")

class AssetDisposal(models.Model):
    """AssetDisposal."""
    STATUS = [("draft","Draft"),("approved","Approved"),("completed","Completed"),("rejected","Rejected")]
    reference = models.CharField(max_length=50, unique=True)
    asset = models.OneToOneField(Asset, on_delete=models.PROTECT, related_name="disposal")
    disposal_date = models.DateField()
    disposal_method = models.CharField(max_length=30, choices=[
        ("sale","Sale"),
        ("auction","Auction"),
        ("scrap","Scrap"),
        ("donation","Donation"),
        ("write_off","Write Off"),
    ])
    proceeds = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="asset_disposals_requested")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="asset_disposals_approved")
    created_at = models.DateTimeField(auto_now_add=True)

# Inventory / stores
class Store(models.Model):
    """Store."""
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=150)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="stores")
    location = models.CharField(max_length=180, blank=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class InventoryItem(models.Model):
    """InventoryItem."""
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=180)
    unit = models.CharField(max_length=30, default="Each")
    category = models.CharField(max_length=100, blank=True)
    reorder_level = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    inventory_account = models.ForeignKey("coa.Account", on_delete=models.PROTECT, related_name="inventory_items")
    expense_account = models.ForeignKey("coa.Account", on_delete=models.PROTECT, related_name="inventory_expense_items")
    active = models.BooleanField(default=True)

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class StockBalance(models.Model):
    """StockBalance."""
    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="balances")
    item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT, related_name="balances")
    quantity = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    average_unit_cost = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        """Meta."""
        unique_together = ("store","item")

    @property
    def stock_value(self):
        """stock value."""
        return self.quantity * self.average_unit_cost

class StockMovement(models.Model):
    """StockMovement."""
    TYPES = [
        ("receipt","Receipt"),
        ("issue","Issue"),
        ("transfer_in","Transfer In"),
        ("transfer_out","Transfer Out"),
        ("adjustment_in","Adjustment In"),
        ("adjustment_out","Adjustment Out"),
    ]
    reference = models.CharField(max_length=50, unique=True)
    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="movements")
    item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT, related_name="movements")
    movement_type = models.CharField(max_length=30, choices=TYPES)
    movement_date = models.DateField()
    quantity = models.DecimalField(max_digits=18, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    source_reference = models.CharField(max_length=100, blank=True)
    remarks = models.TextField(blank=True)
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.quantity <= 0:
            raise ValidationError("Stock movement quantity must be greater than zero.")

class StockCount(models.Model):
    """StockCount."""
    STATUS = [("draft","Draft"),("counted","Counted"),("approved","Approved"),("posted","Posted")]
    reference = models.CharField(max_length=50, unique=True)
    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="stock_counts")
    count_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="stock_counts_created")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="stock_counts_approved")
    created_at = models.DateTimeField(auto_now_add=True)

class StockCountLine(models.Model):
    """StockCountLine."""
    stock_count = models.ForeignKey(StockCount, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT)
    system_quantity = models.DecimalField(max_digits=18, decimal_places=2)
    counted_quantity = models.DecimalField(max_digits=18, decimal_places=2)

    @property
    def variance(self):
        """variance."""
        return self.counted_quantity - self.system_quantity
