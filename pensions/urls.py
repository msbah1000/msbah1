"""Module: urls.
"""
from django.urls import path
from . import views
app_name="pensions"
urlpatterns=[
path("",views.dashboard,name="dashboard"),
path("schemes/",views.scheme_list,name="scheme_list"),path("schemes/new/",views.scheme_create,name="scheme_create"),
path("members/",views.member_list,name="member_list"),path("members/new/",views.member_create,name="member_create"),
path("contributions/",views.contribution_list,name="contribution_list"),path("contributions/new/",views.contribution_create,name="contribution_create"),
path("retirements/",views.retirement_list,name="retirement_list"),path("retirements/new/",views.retirement_create,name="retirement_create"),path("retirements/<int:pk>/approve/",views.retirement_approve,name="retirement_approve"),
path("gratuities/",views.gratuity_list,name="gratuity_list"),path("gratuities/new/",views.gratuity_create,name="gratuity_create"),
path("survivors/",views.survivor_list,name="survivor_list"),path("survivors/new/",views.survivor_create,name="survivor_create"),
path("deductions/",views.deduction_list,name="deduction_list"),path("deductions/new/",views.deduction_create,name="deduction_create"),
path("payroll/",views.payroll_list,name="payroll_list"),path("payroll/new/",views.payroll_create,name="payroll_create"),path("payroll/<int:pk>/approve/",views.payroll_approve,name="payroll_approve"),
path("payment-batches/",views.batch_list,name="batch_list"),path("payment-batches/new/",views.batch_create,name="batch_create"),
]
