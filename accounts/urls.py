"""Module: urls.
"""
from django.urls import path
from .views import GIFMISLoginView, logout_view, profile
app_name='accounts'; urlpatterns=[path('login/',GIFMISLoginView.as_view(),name='login'),path('logout/',logout_view,name='logout'),path('profile/',profile,name='profile')]
