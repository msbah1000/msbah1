"""Module: urls.
"""
from django.urls import path
from . import views
app_name="contracts"
urlpatterns=[
path("",views.dashboard,name="dashboard"),
path("contracts/",views.contract_list,name="contract_list"),path("contracts/new/",views.contract_create,name="contract_create"),path("contracts/<int:pk>/",views.contract_detail,name="contract_detail"),path("contracts/<int:pk>/close/",views.contract_close,name="contract_close"),
path("milestones/new/",views.milestone_create,name="milestone_create"),path("guarantees/new/",views.guarantee_create,name="guarantee_create"),
path("variations/",views.variation_list,name="variation_list"),path("variations/new/",views.variation_create,name="variation_create"),path("variations/<int:pk>/approve/",views.variation_approve,name="variation_approve"),
path("extensions/",views.extension_list,name="extension_list"),path("extensions/new/",views.extension_create,name="extension_create"),path("extensions/<int:pk>/approve/",views.extension_approve,name="extension_approve"),
path("claims/",views.claim_list,name="claim_list"),path("claims/new/",views.claim_create,name="claim_create"),
path("disputes/",views.dispute_list,name="dispute_list"),path("disputes/new/",views.dispute_create,name="dispute_create"),
path("certificates/",views.certificate_list,name="certificate_list"),path("certificates/new/",views.certificate_create,name="certificate_create"),
path("performance/",views.performance_list,name="performance_list"),path("performance/new/",views.performance_create,name="performance_create"),
path("frameworks/",views.framework_list,name="framework_list"),path("frameworks/new/",views.framework_create,name="framework_create"),path("frameworks/supplier/new/",views.framework_supplier_create,name="framework_supplier_create"),
]
