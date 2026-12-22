"""Module: urls.
"""
from django.urls import path
from . import views

app_name="debt"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("creditors/", views.creditor_list, name="creditor_list"),
    path("creditors/new/", views.creditor_create, name="creditor_create"),
    path("loans/", views.loan_list, name="loan_list"),
    path("loans/new/", views.loan_create, name="loan_create"),
    path("loans/<int:pk>/", views.loan_detail, name="loan_detail"),
    path("disbursements/new/", views.disbursement_create, name="disbursement_create"),
    path("disbursements/<int:pk>/receive/", views.disbursement_receive, name="disbursement_receive"),
    path("service-schedule/new/", views.schedule_create, name="schedule_create"),
    path("service-payments/new/", views.payment_create, name="payment_create"),
    path("service-payments/<int:pk>/post/", views.payment_post, name="payment_post"),
    path("guarantees/", views.guarantee_list, name="guarantee_list"),
    path("guarantees/new/", views.guarantee_create, name="guarantee_create"),
]
