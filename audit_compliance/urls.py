"""Module: urls.
"""
from django.urls import path
from . import views

app_name="audit_compliance"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("risks/", views.risk_list, name="risk_list"),
    path("risks/new/", views.risk_create, name="risk_create"),
    path("plans/", views.plan_list, name="plan_list"),
    path("plans/new/", views.plan_create, name="plan_create"),
    path("engagements/", views.engagement_list, name="engagement_list"),
    path("engagements/new/", views.engagement_create, name="engagement_create"),
    path("findings/", views.finding_list, name="finding_list"),
    path("findings/new/", views.finding_create, name="finding_create"),
    path("actions/", views.action_list, name="action_list"),
    path("actions/new/", views.action_create, name="action_create"),
    path("rules/", views.rule_list, name="rule_list"),
    path("rules/new/", views.rule_create, name="rule_create"),
    path("alerts/", views.alert_list, name="alert_list"),
    path("alerts/scan/", views.scan, name="scan"),
    path("alerts/<int:pk>/resolve/", views.resolve_alert, name="resolve_alert"),
]
