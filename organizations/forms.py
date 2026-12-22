"""Module: forms."""
from django.forms import ModelForm
from .models import OrganizationUnit
class OrganizationUnitForm(ModelForm):
 """Class: Meta."""
 """Class: OrganizationUnitForm."""
 class Meta: model=OrganizationUnit; fields='__all__'
