"""Module: urls.
"""
from django.urls import path
from . import views

app_name="advances"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("types/", views.type_list, name="type_list"),
    path("types/new/", views.type_create, name="type_create"),
    path("register/", views.advance_list, name="advance_list"),
    path("register/new/", views.advance_create, name="advance_create"),
    path("register/<int:pk>/", views.advance_detail, name="advance_detail"),
    path("register/<int:pk>/submit/", views.advance_submit, name="advance_submit"),
    path("register/<int:pk>/approve/", views.advance_approve, name="advance_approve"),
    path("register/<int:pk>/pay/", views.advance_pay, name="advance_pay"),
    path("retirements/new/", views.retirement_create, name="retirement_create"),
    path("retirements/<int:pk>/submit/", views.retirement_submit, name="retirement_submit"),
    path("retirements/<int:pk>/approve/", views.retirement_approve, name="retirement_approve"),
    path("petty-cash/", views.petty_fund_list, name="petty_fund_list"),
    path("petty-cash/new/", views.petty_fund_create, name="petty_fund_create"),
    path("petty-cash/transactions/", views.petty_txn_list, name="petty_txn_list"),
    path("petty-cash/transactions/new/", views.petty_txn_create, name="petty_txn_create"),
    path("claims/", views.claim_list, name="claim_list"),
    path("claims/new/", views.claim_create, name="claim_create"),
]
