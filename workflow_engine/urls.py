"""Module: urls.
"""
from django.urls import path
from . import views

app_name="workflow_engine"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("tasks/", views.task_list, name="task_list"),
    path("tasks/<int:pk>/", views.task_detail, name="task_detail"),
    path("tasks/<int:pk>/<str:decision>/", views.task_action, name="task_action"),
    path("history/", views.history, name="history"),
    path("delegations/", views.delegation_list, name="delegation_list"),
    path("delegations/new/", views.delegation_create, name="delegation_create"),
    path("definitions/", views.definition_list, name="definition_list"),
    path("definitions/new/", views.definition_create, name="definition_create"),
    path("steps/new/", views.step_create, name="step_create"),
    path("escalations/", views.escalation_list, name="escalation_list"),
    path("escalations/new/", views.escalation_create, name="escalation_create"),
    path("escalations/run/", views.escalation_run, name="escalation_run"),
]
