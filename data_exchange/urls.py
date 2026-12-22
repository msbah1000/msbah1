"""Module: urls.
"""
from django.urls import path
from . import views

app_name = "data_exchange"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("<str:dataset>/upload/", views.upload, name="upload"),
    path("<str:dataset>/template/", views.template_download, name="template"),
    path("<str:dataset>/export/", views.export_download, name="export"),
    path("jobs/<int:pk>/", views.job_detail, name="job_detail"),
]
