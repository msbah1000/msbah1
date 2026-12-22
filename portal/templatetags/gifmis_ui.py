"""Module: gifmis ui.
"""
from django import template
register = template.Library()

@register.filter
def money(value):
    """money."""
    try:
        return f"{value:,.2f}"
    except Exception:
        return value

@register.filter
def status_class(value):
    """status class."""
    value = (value or "").lower()
    if value in {"approved","paid","completed","posted","active","reconciled","validated","received"}:
        return "kpi-good"
    if value in {"rejected","failed","overdue","cancelled","critical","exception"}:
        return "kpi-bad"
    return "kpi-warn"
