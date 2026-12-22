"""Module: forms.
"""
from django import forms
from .models import SalaryGrade, EstablishmentPost, Employee, AllowanceType, DeductionType, PayrollRun, PayrollPaymentBatch

class SalaryGradeForm(forms.ModelForm):
    """SalaryGradeForm."""
    class Meta:
        """Meta."""
        model = SalaryGrade
        fields = "__all__"

class EstablishmentPostForm(forms.ModelForm):
    """EstablishmentPostForm."""
    class Meta:
        """Meta."""
        model = EstablishmentPost
        fields = "__all__"

class EmployeeForm(forms.ModelForm):
    """EmployeeForm."""
    class Meta:
        """Meta."""
        model = Employee
        fields = "__all__"

class AllowanceTypeForm(forms.ModelForm):
    """AllowanceTypeForm."""
    class Meta:
        """Meta."""
        model = AllowanceType
        fields = "__all__"

class DeductionTypeForm(forms.ModelForm):
    """DeductionTypeForm."""
    class Meta:
        """Meta."""
        model = DeductionType
        fields = "__all__"

class PayrollRunForm(forms.ModelForm):
    """PayrollRunForm."""
    class Meta:
        """Meta."""
        model = PayrollRun
        fields = ["fiscal_year","period","organization","description"]

class PayrollPaymentBatchForm(forms.ModelForm):
    """PayrollPaymentBatchForm."""
    class Meta:
        """Meta."""
        model = PayrollPaymentBatch
        fields = ["treasury_bank_account"]
