"""Module: views.
"""
from core.tenancy import tenant_model
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from .forms import (
    AssetCategoryForm, AssetForm, AssetTransferForm, AssetMaintenanceForm,
    AssetDisposalForm, StoreForm, InventoryItemForm, StockMovementForm, StockCountForm
)
from .models import AssetCategory, Asset, AssetTransfer, AssetMaintenance, AssetDisposal, Store, InventoryItem, StockBalance, StockMovement, StockCount
from .services import next_asset_tag, _seq, process_stock_movement, build_stock_count_lines

@login_required
def dashboard(request):
    """dashboard."""
    return render(request, "assets/dashboard.html", {
        "asset_count": tenant_model(Asset, request.user, organization_field="organization").exclude(status="disposed").count(),
        "asset_value": sum((x.acquisition_cost for x in tenant_model(Asset, request.user, organization_field="organization").all()), 0),
        "nbv": sum((x.net_book_value for x in tenant_model(Asset, request.user, organization_field="organization").all()), 0),
        "stores": tenant_model(Store, request.user, organization_field="organization").filter(active=True).count(),
        "inventory_items": InventoryItem.objects.filter(active=True).count(),
        "low_stock": StockBalance.objects.filter(quantity__lte=0).count(),
        "recent_assets": tenant_model(Asset, request.user, organization_field="organization").select_related("category","organization")[:8],
    })

@login_required
def category_list(request):
    """category list."""
    return render(request, "assets/category_list.html", {"items":AssetCategory.objects.all()})

@login_required
def category_create(request):
    """category create."""
    form = AssetCategoryForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Asset category created.")
        return redirect("assets:category_list")
    return render(request, "assets/simple_form.html", {"form":form,"title":"New Asset Category"})

@login_required
def asset_list(request):
    """asset list."""
    return render(request, "assets/asset_list.html", {"items":tenant_model(Asset, request.user, organization_field="organization").select_related("category","organization")})

@login_required
def asset_create(request):
    """asset create."""
    form = AssetForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.asset_tag = next_asset_tag()
        item.created_by = request.user
        try:
            item.full_clean()
            item.save()
            messages.success(request, f"Asset {item.asset_tag} registered.")
            return redirect("assets:asset_detail", pk=item.pk)
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "assets/simple_form.html", {"form":form,"title":"Register Government Asset"})

@login_required
def asset_detail(request, pk):
    """asset detail."""
    return render(request, "assets/asset_detail.html", {"item":get_object_or_404(tenant_model(Asset, request.user, organization_field="organization"), pk=pk)})

@login_required
def transfer_create(request):
    """transfer create."""
    form = AssetTransferForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("ATR")
        item.requested_by = request.user
        item.save()
        messages.success(request, f"Transfer {item.reference} created.")
        return redirect("assets:asset_detail", pk=item.asset_id)
    return render(request, "assets/simple_form.html", {"form":form,"title":"Asset Transfer"})

@login_required
def maintenance_create(request):
    """maintenance create."""
    form = AssetMaintenanceForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("AMT")
        item.recorded_by = request.user
        item.save()
        messages.success(request, "Maintenance record created.")
        return redirect("assets:asset_detail", pk=item.asset_id)
    return render(request, "assets/simple_form.html", {"form":form,"title":"Asset Maintenance"})

@login_required
def disposal_create(request):
    """disposal create."""
    form = AssetDisposalForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("ADS")
        item.requested_by = request.user
        item.save()
        messages.success(request, "Disposal request created.")
        return redirect("assets:asset_detail", pk=item.asset_id)
    return render(request, "assets/simple_form.html", {"form":form,"title":"Asset Disposal Request"})

@login_required
def store_list(request):
    """store list."""
    return render(request, "assets/store_list.html", {"items":tenant_model(Store, request.user, organization_field="organization").select_related("organization")})

@login_required
def store_create(request):
    """store create."""
    form = StoreForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("assets:store_list")
    return render(request, "assets/simple_form.html", {"form":form,"title":"New Store"})

@login_required
def item_list(request):
    """item list."""
    return render(request, "assets/item_list.html", {"items":tenant_model(InventoryItem, request.user, organization_field="store__organization").all()})

@login_required
def item_create(request):
    """item create."""
    form = InventoryItemForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("assets:item_list")
    return render(request, "assets/simple_form.html", {"form":form,"title":"New Inventory Item"})

@login_required
def balance_list(request):
    """balance list."""
    return render(request, "assets/balance_list.html", {"items":StockBalance.objects.select_related("store","item")})

@login_required
def movement_list(request):
    """movement list."""
    return render(request, "assets/movement_list.html", {"items":StockMovement.objects.select_related("store","item")[:500]})

@login_required
def movement_create(request):
    """movement create."""
    form = StockMovementForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("STM")
        item.processed_by = request.user
        try:
            item.full_clean()
            process_stock_movement(item)
            messages.success(request, f"Stock movement {item.reference} posted.")
            return redirect("assets:movement_list")
        except Exception as e:
            form.add_error(None, str(e))
    return render(request, "assets/simple_form.html", {"form":form,"title":"New Stock Movement"})

@login_required
def count_list(request):
    """count list."""
    return render(request, "assets/count_list.html", {"items":StockCount.objects.select_related("store")})

@login_required
def count_create(request):
    """count create."""
    form = StockCountForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.reference = _seq("STC")
        item.created_by = request.user
        item.save()
        build_stock_count_lines(item)
        messages.success(request, f"Stock count {item.reference} created.")
        return redirect("assets:count_detail", pk=item.pk)
    return render(request, "assets/simple_form.html", {"form":form,"title":"New Stock Count"})

@login_required
def count_detail(request, pk):
    """count detail."""
    return render(request, "assets/count_detail.html", {"item":get_object_or_404(StockCount, pk=pk)})
