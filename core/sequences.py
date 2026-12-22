"""Module: sequences.
"""
from django.core.exceptions import ImproperlyConfigured
from .models import SystemSequence

def current_fiscal_year():
    """current fiscal year."""
    from ledger.models import FiscalYear
    fy=FiscalYear.objects.filter(is_current=True,is_closed=False).order_by("-start_date").first()
    if not fy:
        raise ImproperlyConfigured(
            "No open current fiscal year is configured. Document numbering cannot continue safely."
        )
    return fy

def next_reference(document_type, fiscal_year=None, organization=None, width=7):
    """next reference."""
    fy=fiscal_year or current_fiscal_year()
    return SystemSequence.next_reference(
        fiscal_year=fy,
        document_type=document_type,
        organization=organization,
        width=width,
    )
