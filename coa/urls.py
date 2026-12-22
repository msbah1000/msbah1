"""Module: urls.
"""
from django.urls import path
from . import views
app_name="coa"
urlpatterns=[
    path("",views.dashboard,name="dashboard"),
    path("accounts/",views.list_view,name="list"),
    path("accounts/new/",views.form_view,name="create"),
    path("accounts/<int:pk>/edit/",views.form_view,name="edit"),
    path("dimensions/",views.dimension_list,name="dimension_list"),
    path("dimensions/new/",views.dimension_create,name="dimension_create"),
    path("versions/",views.version_list,name="version_list"),
    path("versions/new/",views.version_create,name="version_create"),
    path("crosswalks/",views.crosswalk_list,name="crosswalk_list"),
    path("crosswalks/new/",views.crosswalk_create,name="crosswalk_create"),
    path("coding-templates/",views.template_list,name="template_list"),
    path("coding-templates/new/",views.template_create,name="template_create"),
    path("coding-blocks/",views.coding_block_list,name="coding_block_list"),
    path("coding-blocks/new/",views.coding_block_create,name="coding_block_create"),
]
