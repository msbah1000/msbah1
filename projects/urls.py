"""Module: urls.
"""
from django.urls import path
from . import views

app_name="projects"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("donors/", views.donor_list, name="donor_list"),
    path("donors/new/", views.donor_create, name="donor_create"),
    path("register/", views.project_list, name="project_list"),
    path("register/new/", views.project_create, name="project_create"),
    path("register/<int:pk>/", views.project_detail, name="project_detail"),
    path("funding-agreements/new/", views.agreement_create, name="agreement_create"),
    path("disbursements/new/", views.disbursement_create, name="disbursement_create"),
    path("disbursements/<int:pk>/receive/", views.disbursement_receive, name="disbursement_receive"),
    path("milestones/new/", views.milestone_create, name="milestone_create"),
    path("expenditures/new/", views.expenditure_create, name="expenditure_create"),
    path("progress/new/", views.progress_create, name="progress_create"),
]
