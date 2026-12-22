"""Module: admin.
"""
from django.contrib import admin
from .models import DocumentTemplate, GeneratedDocument, VerificationEvent, DocumentVoidRecord

admin.site.register(DocumentTemplate)
admin.site.register(GeneratedDocument)
admin.site.register(VerificationEvent)
admin.site.register(DocumentVoidRecord)
