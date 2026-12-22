"""Module: context processors.
"""
from .services import MODULES

def portal_context(request):
    """portal context."""
    groups = {}
    for item in MODULES:
        groups.setdefault(item["group"], []).append(item)
    return {
        "gifmis_module_groups": groups,
    }
