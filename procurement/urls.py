"""Module: urls.
"""
from django.urls import path
from . import views

app_name="procurement"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("suppliers/", views.supplier_list, name="supplier_list"),
    path("suppliers/new/", views.supplier_create, name="supplier_create"),
    path("requisitions/", views.requisition_list, name="requisition_list"),
    path("requisitions/new/", views.requisition_create, name="requisition_create"),
    path("requisitions/<int:pk>/", views.requisition_detail, name="requisition_detail"),
    path("requisitions/<int:pk>/submit/", views.requisition_submit, name="requisition_submit"),
    path("requisitions/<int:pk>/approve/", views.requisition_approve, name="requisition_approve"),
    path("requisitions/<int:pk>/purchase-order/", views.po_create, name="po_create"),
    path("purchase-orders/", views.po_list, name="po_list"),
    path("purchase-orders/<int:pk>/", views.po_detail, name="po_detail"),
    path("purchase-orders/<int:pk>/receive/", views.receipt_create, name="receipt_create"),
    path("goods-receipts/<int:pk>/", views.receipt_detail, name="receipt_detail"),
    path("goods-receipts/<int:pk>/confirm/", views.receipt_confirm, name="receipt_confirm"),
]
