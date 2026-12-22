"""Module: urls.
"""
from django.urls import path
from . import views
app_name='organizations'; urlpatterns=[path('',views.list_view,name='list'),path('new/',views.form_view,name='create'),path('<int:pk>/edit/',views.form_view,name='edit')]
