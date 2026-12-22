"""Module: models.
"""
import hashlib
import json
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction

class AuditLog(models.Model):
    """AuditLog."""
    ACTIONS=[
        ("create","Create"),("update","Update"),("delete","Delete"),
        ("approve","Approve"),("reject","Reject"),("post","Post"),
        ("login","Login"),("logout","Logout"),("security","Security"),("other","Other")
    ]
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True)
    action=models.CharField(max_length=20,choices=ACTIONS)
    module=models.CharField(max_length=60)
    record_reference=models.CharField(max_length=100,blank=True)
    description=models.TextField()
    previous_value=models.JSONField(null=True,blank=True)
    new_value=models.JSONField(null=True,blank=True)
    ip_address=models.GenericIPAddressField(null=True,blank=True)
    correlation_id=models.CharField(max_length=100,blank=True,db_index=True)
    session_key=models.CharField(max_length=100,blank=True)
    user_agent=models.TextField(blank=True)
    business_entity_code=models.CharField(max_length=2,blank=True)
    previous_hash=models.CharField(max_length=64,blank=True)
    event_hash=models.CharField(max_length=64,unique=True,blank=True)
    created_at=models.DateTimeField(auto_now_add=True)

    class Meta:
        """Meta."""
        ordering=["-created_at"]

    def _hash_payload(self):
        """hash payload."""
        payload={
            "user_id":self.user_id,
            "action":self.action,
            "module":self.module,
            "record_reference":self.record_reference,
            "description":self.description,
            "previous_value":self.previous_value,
            "new_value":self.new_value,
            "ip_address":self.ip_address,
            "correlation_id":self.correlation_id,
            "session_key":self.session_key,
            "business_entity_code":self.business_entity_code,
            "previous_hash":self.previous_hash,
        }
        return hashlib.sha256(
            json.dumps(payload,sort_keys=True,default=str,separators=(",",":")).encode()
        ).hexdigest()

    def save(self,*args,**kwargs):
        """save."""
        if self.pk:
            raise ValidationError("Audit log records are immutable.")

        try:
            from .context import get_audit_context
            ctx=get_audit_context()
            self.correlation_id=self.correlation_id or ctx.get("correlation_id","")
            self.ip_address=self.ip_address or ctx.get("ip_address")
            self.session_key=self.session_key or ctx.get("session_key","")
            self.user_agent=self.user_agent or ctx.get("user_agent","")
            self.business_entity_code=self.business_entity_code or ctx.get("business_entity_code","")
        except Exception:
            pass

        with transaction.atomic():
            previous=AuditLog.objects.select_for_update().order_by("-id").first()
            self.previous_hash=previous.event_hash if previous else ""
            self.event_hash=self._hash_payload()
            return super().save(*args,**kwargs)

    def delete(self,*args,**kwargs):
        """delete."""
        raise ValidationError("Audit log records cannot be deleted through the application.")
