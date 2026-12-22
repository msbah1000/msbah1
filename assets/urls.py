"""Module: urls.
"""
from django.urls import path
from . import views

app_name="assets"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("categories/", views.category_list, name="category_list"),
    path("categories/new/", views.category_create, name="category_create"),
    path("register/", views.asset_list, name="asset_list"),
    path("register/new/", views.asset_create, name="asset_create"),
    path("register/<int:pk>/", views.asset_detail, name="asset_detail"),
    path("transfers/new/", views.transfer_create, name="transfer_create"),
    path("maintenance/new/", views.maintenance_create, name="maintenance_create"),
    path("disposals/new/", views.disposal_create, name="disposal_create"),
    path("stores/", views.store_list, name="store_list"),
    path("stores/new/", views.store_create, name="store_create"),
    path("inventory-items/", views.item_list, name="item_list"),
    path("inventory-items/new/", views.item_create, name="item_create"),
    path("stock-balances/", views.balance_list, name="balance_list"),
    path("stock-movements/", views.movement_list, name="movement_list"),
    path("stock-movements/new/", views.movement_create, name="movement_create"),
    path("stock-counts/", views.count_list, name="count_list"),
    path("stock-counts/new/", views.count_create, name="count_create"),
    path("stock-counts/<int:pk>/", views.count_detail, name="count_detail"),
]
