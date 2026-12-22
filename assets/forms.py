"""Module: forms.
"""
from django import forms
from .models import (
    AssetCategory, Asset, AssetTransfer, AssetMaintenance, AssetDisposal,
    Store, InventoryItem, StockMovement, StockCount
)

class AssetCategoryForm(forms.ModelForm):
    """AssetCategoryForm."""
    class Meta:
        """Meta."""
        model = AssetCategory
        fields = "__all__"

class AssetForm(forms.ModelForm):
    """AssetForm."""
    class Meta:
        """Meta."""
        model = Asset
        exclude = ["asset_tag","accumulated_depreciation","created_by","created_at"]

class AssetTransferForm(forms.ModelForm):
    """AssetTransferForm."""
    class Meta:
        """Meta."""
        model = AssetTransfer
        fields = ["asset","from_organization","to_organization","from_location","to_location","reason"]

class AssetMaintenanceForm(forms.ModelForm):
    """AssetMaintenanceForm."""
    class Meta:
        """Meta."""
        model = AssetMaintenance
        fields = ["asset","maintenance_date","provider","description","cost","next_due_date"]

class AssetDisposalForm(forms.ModelForm):
    """AssetDisposalForm."""
    class Meta:
        """Meta."""
        model = AssetDisposal
        fields = ["asset","disposal_date","disposal_method","proceeds","reason"]

class StoreForm(forms.ModelForm):
    """StoreForm."""
    class Meta:
        """Meta."""
        model = Store
        fields = "__all__"

class InventoryItemForm(forms.ModelForm):
    """InventoryItemForm."""
    class Meta:
        """Meta."""
        model = InventoryItem
        fields = "__all__"

class StockMovementForm(forms.ModelForm):
    """StockMovementForm."""
    class Meta:
        """Meta."""
        model = StockMovement
        fields = ["store","item","movement_type","movement_date","quantity","unit_cost","source_reference","remarks"]

class StockCountForm(forms.ModelForm):
    """StockCountForm."""
    class Meta:
        """Meta."""
        model = StockCount
        fields = ["store","count_date"]
