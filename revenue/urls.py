"""Module: urls.
"""
from django.urls import path
from . import views

app_name="revenue"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("categories/", views.category_list, name="category_list"),
    path("categories/new/", views.category_create, name="category_create"),
    path("sources/", views.source_list, name="source_list"),
    path("sources/new/", views.source_create, name="source_create"),
    path("payers/", views.payer_list, name="payer_list"),
    path("payers/new/", views.payer_create, name="payer_create"),
    path("assessments/", views.assessment_list, name="assessment_list"),
    path("assessments/new/", views.assessment_create, name="assessment_create"),
    path("assessments/<int:pk>/", views.assessment_detail, name="assessment_detail"),
    path("assessments/<int:pk>/issue/", views.assessment_issue, name="assessment_issue"),
    path("collections/", views.collection_list, name="collection_list"),
    path("collections/new/", views.collection_create, name="collection_create"),
    path("collections/<int:pk>/", views.collection_detail, name="collection_detail"),
    path("collections/<int:pk>/post/", views.collection_post, name="collection_post"),
    path("deposits/", views.deposit_list, name="deposit_list"),
    path("deposits/new/", views.deposit_create, name="deposit_create"),
    path("deposits/<int:pk>/", views.deposit_detail, name="deposit_detail"),
    path("deposits/<int:pk>/confirm/", views.deposit_confirm, name="deposit_confirm"),
    path("reconciliations/", views.reconciliation_list, name="reconciliation_list"),
    path("reconciliations/new/", views.reconciliation_create, name="reconciliation_create"),
]
