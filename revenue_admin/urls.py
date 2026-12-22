"""Module: urls.
"""
from django.urls import path
from . import views
app_name="revenue_admin"
urlpatterns=[
path("",views.dashboard,name="dashboard"),
path("taxpayers/",views.taxpayer_list,name="taxpayer_list"),path("taxpayers/new/",views.taxpayer_create,name="taxpayer_create"),
path("revenue-types/",views.revenue_type_list,name="revenue_type_list"),path("revenue-types/new/",views.revenue_type_create,name="revenue_type_create"),
path("declarations/",views.declaration_list,name="declaration_list"),path("declarations/new/",views.declaration_create,name="declaration_create"),
path("assessments/",views.assessment_list,name="assessment_list"),path("assessments/new/",views.assessment_create,name="assessment_create"),
path("payments/",views.payment_list,name="payment_list"),path("payments/new/",views.payment_create,name="payment_create"),path("payments/<int:pk>/allocate/",views.payment_allocate,name="payment_allocate"),
path("customs/",views.customs_list,name="customs_list"),path("customs/new/",views.customs_create,name="customs_create"),
path("non-tax/",views.nontax_list,name="nontax_list"),path("non-tax/new/",views.nontax_create,name="nontax_create"),
path("refunds/",views.refund_list,name="refund_list"),path("refunds/new/",views.refund_create,name="refund_create"),
path("exemptions/",views.exemption_list,name="exemption_list"),path("exemptions/new/",views.exemption_create,name="exemption_create"),
path("forecasts/",views.forecast_list,name="forecast_list"),path("forecasts/new/",views.forecast_create,name="forecast_create"),
path("reconciliation/",views.reconciliation_list,name="reconciliation_list"),path("reconciliation/new/",views.reconciliation_create,name="reconciliation_create"),
]
