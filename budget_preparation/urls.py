"""Module: urls.
"""
from django.urls import path
from . import views
app_name="budget_preparation"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("cycles/", views.cycle_list, name="cycle_list"),
    path("cycles/new/", views.cycle_create, name="cycle_create"),
    path("call-circular/new/", views.circular_create, name="circular_create"),
    path("ceilings/", views.ceiling_list, name="ceiling_list"),
    path("ceilings/new/", views.ceiling_create, name="ceiling_create"),
    path("submissions/", views.submission_list, name="submission_list"),
    path("submissions/new/", views.submission_create, name="submission_create"),
    path("submissions/<int:pk>/", views.submission_detail, name="submission_detail"),
    path("submissions/<int:pk>/submit/", views.submission_submit, name="submission_submit"),
    path("negotiations/new/", views.negotiation_create, name="negotiation_create"),
    path("cabinet-ceilings/", views.cabinet_list, name="cabinet_list"),
    path("cabinet-ceilings/new/", views.cabinet_create, name="cabinet_create"),
    path("appropriation/", views.appropriation_list, name="appropriation_list"),
    path("appropriation/new/", views.appropriation_create, name="appropriation_create"),
    path("supplementary/", views.supplementary_list, name="supplementary_list"),
    path("supplementary/new/", views.supplementary_create, name="supplementary_create"),
    path("virements/", views.virement_list, name="virement_list"),
    path("virements/new/", views.virement_create, name="virement_create"),
    path("virements/<int:pk>/approve/", views.virement_approve, name="virement_approve"),
    path("estimate-book/new/", views.estimate_book_create, name="estimate_book_create"),
]
