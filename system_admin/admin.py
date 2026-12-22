"""Module: admin.
"""
from django.contrib import admin
from .models import *

admin.site.register(SystemSetting)
admin.site.register(RoleProfile)
admin.site.register(ApprovalMatrix)
admin.site.register(UserSecurityProfile)
admin.site.register(DocumentAttachment)
admin.site.register(Notification)
admin.site.register(IntegrationEndpoint)
admin.site.register(IntegrationLog)
admin.site.register(ApiClient)
admin.site.register(BackupRecord)
