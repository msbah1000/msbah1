"""Module: models."""
from django.conf import settings
from django.db import models
class ApprovalRequest(models.Model):
 """Class: ApprovalRequest."""
 STATUS=[('pending','Pending'),('approved','Approved'),('rejected','Rejected'),('returned','Returned')]
 module=models.CharField(max_length=50); reference=models.CharField(max_length=80); title=models.CharField(max_length=200); submitted_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='submitted_approvals'); assigned_to=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='approval_queue',null=True,blank=True); status=models.CharField(max_length=20,choices=STATUS,default='pending'); amount=models.DecimalField(max_digits=18,decimal_places=2,null=True,blank=True); remarks=models.TextField(blank=True); submitted_at=models.DateTimeField(auto_now_add=True); decided_at=models.DateTimeField(null=True,blank=True)
 """Class: Meta."""
 class Meta: ordering=['-submitted_at']
 """Handle str."""
 def __str__(self): return f'{self.reference} - {self.title}'
