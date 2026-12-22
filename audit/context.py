"""Module: context.
"""
from contextvars import ContextVar
_request_context=ContextVar("gifmis_audit_request_context",default={})

def set_audit_context(data):
    """set audit context."""
    return _request_context.set(data)

def reset_audit_context(token):
    """reset audit context."""
    _request_context.reset(token)

def get_audit_context():
    """get audit context."""
    return _request_context.get() or {}
