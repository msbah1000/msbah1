"""Module: urls.
"""
from django.urls import path
from . import views

app_name="official_docs"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("documents/", views.document_list, name="document_list"),
    path("documents/<int:pk>/", views.document_detail, name="document_detail"),
    path("documents/<int:pk>/download/", views.download, name="download"),
    path("documents/<int:pk>/void/", views.void_document, name="void_document"),
    path("generate/<str:document_type>/<int:pk>/", views.generate, name="generate"),
    path("verify/", views.verify, name="verify"),
]
