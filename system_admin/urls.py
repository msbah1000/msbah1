"""Module: urls.
"""
from django.urls import path
from . import views, api

app_name="system_admin"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("settings/", views.settings_list, name="settings_list"),
    path("settings/new/", views.settings_create, name="settings_create"),
    path("roles/", views.role_list, name="role_list"),
    path("roles/new/", views.role_create, name="role_create"),
    path("approval-matrix/", views.matrix_list, name="matrix_list"),
    path("approval-matrix/new/", views.matrix_create, name="matrix_create"),
    path("security/", views.security_list, name="security_list"),
    path("security/<int:pk>/", views.security_edit, name="security_edit"),
    path("attachments/", views.attachment_list, name="attachment_list"),
    path("attachments/new/", views.attachment_create, name="attachment_create"),
    path("notifications/", views.notifications, name="notifications"),
    path("notifications/<int:pk>/read/", views.notification_read, name="notification_read"),
    path("integrations/", views.integration_list, name="integration_list"),
    path("integrations/new/", views.integration_create, name="integration_create"),
    path("integration-logs/", views.integration_logs, name="integration_logs"),
    path("api-clients/", views.api_clients, name="api_clients"),
    path("api-clients/generate/", views.api_client_generate, name="api_client_generate"),
    path("backups/", views.backups, name="backups"),
    path("backups/create/", views.backup_create, name="backup_create"),
    path("backups/<int:pk>/restore/", views.backup_restore, name="backup_restore"),
    path("api/health/", api.health, name="api_health"),
    path("api/v1/executive-summary/", api.executive_summary, name="api_executive_summary"),
]
