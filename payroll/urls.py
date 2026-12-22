"""Module: urls.
"""
from django.urls import path
from . import views

app_name="payroll"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("grades/", views.grade_list, name="grade_list"),
    path("grades/new/", views.grade_create, name="grade_create"),
    path("posts/", views.post_list, name="post_list"),
    path("posts/new/", views.post_create, name="post_create"),
    path("employees/", views.employee_list, name="employee_list"),
    path("employees/new/", views.employee_create, name="employee_create"),
    path("allowance-types/", views.allowance_type_list, name="allowance_type_list"),
    path("allowance-types/new/", views.allowance_type_create, name="allowance_type_create"),
    path("deduction-types/", views.deduction_type_list, name="deduction_type_list"),
    path("deduction-types/new/", views.deduction_type_create, name="deduction_type_create"),
    path("runs/", views.run_list, name="run_list"),
    path("runs/new/", views.run_create, name="run_create"),
    path("runs/<int:pk>/", views.run_detail, name="run_detail"),
    path("runs/<int:pk>/calculate/", views.run_calculate, name="run_calculate"),
    path("runs/<int:pk>/validate/", views.run_validate, name="run_validate"),
    path("runs/<int:pk>/submit/", views.run_submit, name="run_submit"),
    path("runs/<int:pk>/approve/", views.run_approve, name="run_approve"),
    path("runs/<int:pk>/post/", views.run_post, name="run_post"),
    path("runs/<int:pk>/payment-batch/", views.batch_create, name="batch_create"),
    path("payment-batches/<int:pk>/", views.batch_detail, name="batch_detail"),
    path("payment-batches/<int:pk>/release/", views.batch_release, name="batch_release"),
    path("payslip-lookup/", views.payslip_lookup, name="payslip_lookup"),
    path("payslip/<int:entry_id>/print/", views.payslip_print, name="payslip_print"),
]
