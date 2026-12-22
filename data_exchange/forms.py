"""Module: forms.
"""
from django import forms

class UploadDataForm(forms.Form):
    """UploadDataForm."""
    file = forms.FileField(help_text="Upload the official GIFMIS .xlsx template or a CSV with identical headers.")
    dry_run = forms.BooleanField(
        required=False,
        initial=False,
        label="Validate only (do not save)",
        help_text="Checks every row and reports errors without changing GIFMIS data."
    )
