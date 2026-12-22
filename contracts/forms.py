"""Module: forms."""
from django import forms
from .models import *

class ContractForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ContractForm."""
    class Meta: model = Contract; exclude = ["reference","created_at"]
class ContractMilestoneForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ContractMilestoneForm."""
    class Meta: model = ContractMilestone; fields = "__all__"
class ContractGuaranteeForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ContractGuaranteeForm."""
    class Meta: model = ContractGuarantee; fields = "__all__"
class ContractVariationForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ContractVariationForm."""
    class Meta: model = ContractVariation; exclude = ["reference","status","requested_by","approved_by","created_at"]
class ContractExtensionForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ContractExtensionForm."""
    class Meta: model = ContractExtension; exclude = ["reference","status","requested_by","approved_by"]
class ContractClaimForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ContractClaimForm."""
    class Meta: model = ContractClaim; exclude = ["reference"]
class ContractDisputeForm(forms.ModelForm):
    """Class: Meta."""
    """Class: ContractDisputeForm."""
    class Meta: model = ContractDispute; exclude = ["reference"]
class PaymentCertificateForm(forms.ModelForm):
    """Class: Meta."""
    """Class: PaymentCertificateForm."""
    class Meta: model = PaymentCertificate; exclude = ["reference","status","approved_by"]
class SupplierPerformanceReviewForm(forms.ModelForm):
    """Class: Meta."""
    """Class: SupplierPerformanceReviewForm."""
    class Meta: model = SupplierPerformanceReview; exclude = ["overall_score","reviewed_by"]
class FrameworkAgreementForm(forms.ModelForm):
    """Class: Meta."""
    """Class: FrameworkAgreementForm."""
    class Meta: model = FrameworkAgreement; exclude = ["reference","created_by","suppliers"]
class FrameworkSupplierForm(forms.ModelForm):
    """Class: Meta."""
    """Class: FrameworkSupplierForm."""
    class Meta: model = FrameworkSupplier; fields = "__all__"
