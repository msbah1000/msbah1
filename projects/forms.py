"""Module: forms.
"""
from django import forms
from .models import Donor, Project, FundingAgreement, ProjectDisbursement, ProjectMilestone, ProjectExpenditure, ProjectProgressReport

class DonorForm(forms.ModelForm):
    """DonorForm."""
    class Meta:
        """Meta."""
        model = Donor
        fields = "__all__"

class ProjectForm(forms.ModelForm):
    """ProjectForm."""
    class Meta:
        """Meta."""
        model = Project
        exclude = ["project_code","created_by","created_at"]

class FundingAgreementForm(forms.ModelForm):
    """FundingAgreementForm."""
    class Meta:
        """Meta."""
        model = FundingAgreement
        exclude = ["reference"]

class ProjectDisbursementForm(forms.ModelForm):
    """ProjectDisbursementForm."""
    class Meta:
        """Meta."""
        model = ProjectDisbursement
        exclude = ["reference","recorded_by","created_at"]

class ProjectMilestoneForm(forms.ModelForm):
    """ProjectMilestoneForm."""
    class Meta:
        """Meta."""
        model = ProjectMilestone
        fields = "__all__"

class ProjectExpenditureForm(forms.ModelForm):
    """ProjectExpenditureForm."""
    class Meta:
        """Meta."""
        model = ProjectExpenditure
        exclude = ["reference","recorded_by","created_at"]

class ProjectProgressReportForm(forms.ModelForm):
    """ProjectProgressReportForm."""
    class Meta:
        """Meta."""
        model = ProjectProgressReport
        exclude = ["prepared_by","created_at"]
