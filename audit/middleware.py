"""Module: middleware.
"""
import uuid
from .context import set_audit_context,reset_audit_context

class AuditContextMiddleware:
    """AuditContextMiddleware."""
    def __init__(self,get_response):
        """init."""
        self.get_response=get_response

    def __call__(self,request):
        """call."""
        correlation_id=request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
        user=getattr(request,"user",None)
        org=getattr(user,"organization",None) if user and getattr(user,"is_authenticated",False) else None
        token=set_audit_context({
            "correlation_id":correlation_id,
            "ip_address":request.META.get("REMOTE_ADDR"),
            "session_key":getattr(getattr(request,"session",None),"session_key","") or "",
            "user_agent":request.META.get("HTTP_USER_AGENT",""),
            "business_entity_code":getattr(org,"be_code","") or "",
        })
        try:
            response=self.get_response(request)
            response["X-Correlation-ID"]=correlation_id
            return response
        finally:
            reset_audit_context(token)
