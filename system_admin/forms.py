"""Module: forms.
"""
from django import forms
from .models import (
    SystemSetting, RoleProfile, ApprovalMatrix, UserSecurityProfile,
    DocumentAttachment, IntegrationEndpoint, ApiClient
)

class SystemSettingForm(forms.ModelForm):
    """SystemSettingForm."""
    class Meta:
        """Meta."""
        model = SystemSetting
        fields = ["key","value","data_type","description","sensitive"]

class RoleProfileForm(forms.ModelForm):
    """RoleProfileForm."""
    class Meta:
        """Meta."""
        model = RoleProfile
        fields = "__all__"

class ApprovalMatrixForm(forms.ModelForm):
    """ApprovalMatrixForm."""
    class Meta:
        """Meta."""
        model = ApprovalMatrix
        fields = "__all__"

class UserSecurityProfileForm(forms.ModelForm):
    """UserSecurityProfileForm."""
    class Meta:
        """Meta."""
        model = UserSecurityProfile
        exclude = ["updated_at"]

class DocumentAttachmentForm(forms.ModelForm):
    """DocumentAttachmentForm."""
    class Meta:
        """Meta."""
        model = DocumentAttachment
        fields = ["module","transaction_reference","title","file","confidential"]

class IntegrationEndpointForm(forms.ModelForm):
    """IntegrationEndpointForm."""
    class Meta:
        """Meta."""
        model = IntegrationEndpoint
        fields = "__all__"

class ApiClientForm(forms.ModelForm):
    """ApiClientForm."""
    class Meta:
        """Meta."""
        model = ApiClient
        fields = ["name","client_id","api_key_hash","active","allowed_scopes"]
