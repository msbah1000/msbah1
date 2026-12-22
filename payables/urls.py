"""Module: urls.
"""
from django.urls import path
from . import views

app_name="payables"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("invoices/", views.invoice_list, name="invoice_list"),
    path("invoices/new/", views.invoice_create, name="invoice_create"),
    path("invoices/<int:pk>/", views.invoice_detail, name="invoice_detail"),
    path("invoices/<int:pk>/match/", views.invoice_match, name="invoice_match"),
    path("invoices/<int:pk>/submit/", views.invoice_submit, name="invoice_submit"),
    path("invoices/<int:pk>/approve/", views.invoice_approve, name="invoice_approve"),
    path("invoices/<int:pk>/voucher/", views.voucher_create, name="voucher_create"),

    path("ageing/", views.ageing, name="ageing"),
    path("supplier/<int:supplier_id>/statement/", views.supplier_statement, name="supplier_statement"),
    path("vouchers/", views.voucher_list, name="voucher_list"),
    path("vouchers/<int:pk>/", views.voucher_detail, name="voucher_detail"),
    path("vouchers/<int:pk>/submit/", views.voucher_submit, name="voucher_submit"),

    path("vouchers/<int:pk>/mda-approve-1/", views.voucher_mda_approve_1, name="voucher_mda_approve_1"),
    path("vouchers/<int:pk>/mda-approve-2/", views.voucher_mda_approve_2, name="voucher_mda_approve_2"),
    path("vouchers/<int:pk>/agd-approve-1/", views.voucher_agd_approve_1, name="voucher_agd_approve_1"),
    path("vouchers/<int:pk>/agd-approve-2/", views.voucher_agd_approve_2, name="voucher_agd_approve_2"),

    # Old route names retained for compatibility.
    path("vouchers/<int:pk>/approve/", views.voucher_approve, name="voucher_approve"),
    path("vouchers/<int:pk>/authorize/", views.voucher_authorize, name="voucher_authorize"),

    path("vouchers/<int:pk>/pay/", views.voucher_pay, name="voucher_pay"),
]
