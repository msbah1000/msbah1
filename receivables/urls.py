"""Module: urls.
"""
from django.urls import path
from . import views
app_name="receivables"
urlpatterns=[
    path("",views.dashboard,name="dashboard"),
    path("customers/",views.customer_list,name="customer_list"),
    path("customers/new/",views.customer_create,name="customer_create"),
    path("customers/<int:customer_id>/statement/",views.customer_statement,name="customer_statement"),
    path("invoices/",views.invoice_list,name="invoice_list"),
    path("invoices/new/",views.invoice_create,name="invoice_create"),
    path("invoices/<int:pk>/",views.invoice_detail,name="invoice_detail"),
    path("invoices/<int:pk>/approve/",views.invoice_approve,name="invoice_approve"),
    path("receipts/",views.receipt_list,name="receipt_list"),
    path("receipts/new/",views.receipt_create,name="receipt_create"),
    path("receipts/<int:pk>/allocate/",views.receipt_allocate,name="receipt_allocate"),
    path("ageing/",views.ageing,name="ageing"),
]
