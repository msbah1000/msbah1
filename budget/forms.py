"""Module: forms.
"""
from django import forms
from .models import (
    Programme, BudgetVersion, BudgetCeiling, BudgetLine, BudgetSubmission,
    Appropriation, BudgetRelease, VirementRequest, SupplementaryBudget,
    SubBudget, SubSubBudgetEntity
)

class ProgrammeForm(forms.ModelForm):
    """ProgrammeForm."""
    class Meta:
        """Meta."""
        model = Programme
        fields = "__all__"

class BudgetVersionForm(forms.ModelForm):
    """BudgetVersionForm."""
    class Meta:
        """Meta."""
        model = BudgetVersion
        fields = ["fiscal_year", "name", "version_type", "status", "notes"]

class BudgetCeilingForm(forms.ModelForm):
    """BudgetCeilingForm."""
    class Meta:
        """Meta."""
        model = BudgetCeiling
        fields = "__all__"

class BudgetLineForm(forms.ModelForm):
    """BudgetLineForm."""
    class Meta:
        """Meta."""
        model = BudgetLine
        fields = ["organization", "sub_budget", "sub_sub_budget_entity", "programme", "account", "fund", "project", "funding_source", "description", "proposed_amount", "approved_amount"]


class SubBudgetForm(forms.ModelForm):
    """SubBudgetForm."""
    class Meta:
        """Meta."""
        model = SubBudget
        fields = ["version", "organization", "programme", "parent", "code", "name", "description", "allocated_amount", "active"]


class SubSubBudgetEntityForm(forms.ModelForm):
    """SubSubBudgetEntityForm."""
    class Meta:
        """Meta."""
        model = SubSubBudgetEntity
        fields = ["sub_budget", "organization", "account", "code", "name", "description", "allocated_amount", "active"]

class BudgetSubmissionForm(forms.ModelForm):
    """BudgetSubmissionForm."""
    class Meta:
        """Meta."""
        model = BudgetSubmission
        fields = ["version", "organization", "justification"]

class AppropriationForm(forms.ModelForm):
    """AppropriationForm."""
    class Meta:
        """Meta."""
        model = Appropriation
        fields = ["version", "organization", "amount", "appropriation_date", "status", "notes"]

class BudgetReleaseForm(forms.ModelForm):
    """BudgetReleaseForm."""
    class Meta:
        """Meta."""
        model = BudgetRelease
        fields = ["fiscal_year", "organization", "release_date", "period_from", "period_to", "amount", "status", "notes"]

class VirementRequestForm(forms.ModelForm):
    """VirementRequestForm."""
    class Meta:
        """Meta."""
        model = VirementRequest
        fields = ["fiscal_year", "organization", "source_line", "destination_line", "amount", "reason"]

class SupplementaryBudgetForm(forms.ModelForm):
    """SupplementaryBudgetForm."""
    class Meta:
        """Meta."""
        model = SupplementaryBudget
        fields = ["fiscal_year", "organization", "budget_line", "amount", "reason"]
