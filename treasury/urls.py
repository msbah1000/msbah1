"""Module: urls.
"""
from django.urls import path
from . import views
app_name="treasury"
urlpatterns=[
    path("",views.dashboard,name="dashboard"),
    path("accounts/",views.account_list,name="account_list"),
    path("accounts/new/",views.account_create,name="account_create"),

    path("payment-schedule/",views.schedule_list,name="schedule_list"),
    path("payment-schedule/new/",views.schedule_create,name="schedule_create"),
    path("payment-schedule/<int:pk>/approve/",views.schedule_approve,name="schedule_approve"),

    path("batches/",views.batch_list,name="batch_list"),
    path("batches/new/",views.batch_create,name="batch_create"),
    path("batches/<int:pk>/",views.batch_detail,name="batch_detail"),
    path("batches/<int:pk>/submit/",views.batch_submit,name="batch_submit"),
    path("batches/<int:pk>/approve/",views.batch_approve,name="batch_approve"),
    path("batches/<int:pk>/release/",views.batch_release,name="batch_release"),
    path("payments/<int:pk>/complete/",views.payment_complete,name="payment_complete"),

    path("transfers/",views.transfer_list,name="transfer_list"),
    path("transfers/new/",views.transfer_create,name="transfer_create"),
    path("transfers/<int:pk>/submit/",views.transfer_submit,name="transfer_submit"),
    path("transfers/<int:pk>/approve/",views.transfer_approve,name="transfer_approve"),
    path("transfers/<int:pk>/execute/",views.transfer_execute,name="transfer_execute"),

    path("forecasts/",views.forecast_list,name="forecast_list"),
    path("forecasts/new/",views.forecast_create,name="forecast_create"),

    path("statements/",views.statement_list,name="statement_list"),
    path("statements/new/",views.statement_create,name="statement_create"),
    path("statements/import/",views.statement_import,name="statement_import"),
    path("statements/<int:pk>/",views.statement_detail,name="statement_detail"),
    path("statements/<int:pk>/match/",views.statement_match,name="statement_match"),

    path("reconciliations/",views.reconciliation_list,name="reconciliation_list"),
    path("reconciliations/from-statement/<int:statement_id>/",views.reconciliation_build,name="reconciliation_build"),
    path("reconciliations/<int:pk>/review/",views.reconciliation_review,name="reconciliation_review"),
    path("reconciliations/<int:pk>/approve/",views.reconciliation_approve,name="reconciliation_approve"),
    path("exceptions/",views.exception_list,name="exception_list"),
]
