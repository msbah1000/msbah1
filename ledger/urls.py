"""Module: urls.
"""
from django.urls import path
from . import views
app_name="ledger"
urlpatterns=[
    path("",views.dashboard,name="dashboard"),
    path("journals/",views.journal_list,name="journal_list"),
    path("journals/new/",views.journal_create,name="journal_create"),
    path("journals/<int:pk>/",views.journal_detail,name="journal_detail"),
    path("journals/<int:pk>/submit/",views.journal_submit,name="journal_submit"),
    path("journals/<int:pk>/approve/",views.journal_approve,name="journal_approve"),
    path("journals/<int:pk>/post/",views.journal_post,name="journal_post"),
    path("journals/<int:pk>/reverse/",views.journal_reverse,name="journal_reverse"),
    path("general-ledger/",views.general_ledger,name="general_ledger"),
    path("trial-balance/",views.trial_balance,name="trial_balance"),
    path("dimensional-report/",views.dimensional_report,name="dimensional_report"),
    path("periods/",views.period_list,name="period_list"),
    path("posting-configuration/",views.posting_configuration,name="posting_configuration"),
]
