"""Module: urls.
"""
from django.urls import path
from . import views

app_name="cash_planning"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("cash-plans/", views.cash_plan_list, name="cash_plan_list"),
    path("cash-plans/new/", views.cash_plan_create, name="cash_plan_create"),
    path("cash-plans/<int:pk>/", views.cash_plan_detail, name="cash_plan_detail"),
    path("cash-plans/<int:pk>/submit/", views.cash_plan_submit, name="cash_plan_submit"),
    path("cash-plans/<int:pk>/approve/", views.cash_plan_approve, name="cash_plan_approve"),
    path("forecasts/", views.forecast_list, name="forecast_list"),
    path("forecasts/new/", views.forecast_create, name="forecast_create"),
    path("forecasts/<int:pk>/approve/", views.forecast_approve, name="forecast_approve"),
    path("warrants/", views.warrant_list, name="warrant_list"),
    path("warrants/new/", views.warrant_create, name="warrant_create"),
    path("warrants/<int:pk>/", views.warrant_detail, name="warrant_detail"),
    path("warrants/<int:pk>/submit/", views.warrant_submit, name="warrant_submit"),
    path("warrants/<int:pk>/approve/", views.warrant_approve, name="warrant_approve"),
    path("releases/new/", views.release_create, name="release_create"),
    path("releases/<int:pk>/execute/", views.release_execute, name="release_execute"),
    path("tsa-decisions/", views.tsa_list, name="tsa_list"),
    path("tsa-decisions/new/", views.tsa_create, name="tsa_create"),
    path("tsa-decisions/<int:pk>/approve/", views.tsa_approve, name="tsa_approve"),
]
