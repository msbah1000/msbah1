"""Module: urls.
"""
from django.urls import path
from . import health
from . import views
app_name='core'; urlpatterns=[path('',views.dashboard,name='dashboard')]
