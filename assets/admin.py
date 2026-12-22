"""Module: admin.
"""
from django.contrib import admin
from .models import *

admin.site.register(AssetCategory)
admin.site.register(Asset)
admin.site.register(AssetTransfer)
admin.site.register(AssetMaintenance)
admin.site.register(AssetDepreciation)
admin.site.register(AssetDisposal)
admin.site.register(Store)
admin.site.register(InventoryItem)
admin.site.register(StockBalance)
admin.site.register(StockMovement)
admin.site.register(StockCount)
admin.site.register(StockCountLine)
