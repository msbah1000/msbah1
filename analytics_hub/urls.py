"""Module: urls.
"""
from django.urls import path
from . import views
app_name="analytics_hub"
urlpatterns=[path("",views.dashboard,name="dashboard")]
