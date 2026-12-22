"""Module: urls.
"""
from django.urls import path
from . import views

app_name = "internal_controls"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("exceptions/", views.exception_list, name="exception_list"),
]
