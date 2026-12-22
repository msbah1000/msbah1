"""Module: official docs tags.
"""
from django import template
register = template.Library()

@register.simple_tag
def doc_generate_url(document_type, pk):
    """doc generate url."""
    from django.urls import reverse
    return reverse("official_docs:generate", args=[document_type, pk])
