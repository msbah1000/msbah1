"""Module: urls.
"""
from django.urls import path
from . import views

app_name = "integration_gateway"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path(
        "webhooks/<str:system_code>/<str:endpoint_code>/",
        views.inbound_webhook,
        name="inbound_webhook",
    ),
]
