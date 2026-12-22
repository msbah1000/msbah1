"""Module: urls.
"""
from django.urls import path
from . import views

app_name = "commitments"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("register/", views.list_view, name="list"),
    path("new/", views.create_view, name="create"),
    path("control-log/", views.control_log, name="control_log"),
    path("<int:pk>/", views.detail_view, name="detail"),
    path("<int:pk>/submit/", views.submit_view, name="submit"),
    path("<int:pk>/approve/", views.approve_view, name="approve"),
    path("<int:pk>/liquidate/", views.liquidate_view, name="liquidate"),
]
