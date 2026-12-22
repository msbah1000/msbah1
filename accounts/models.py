"""Module: models."""
from django.contrib.auth.models import AbstractUser
from django.db import models
class User(AbstractUser):
 """Class: User."""
 employee_number=models.CharField(max_length=50,blank=True,null=True,unique=True); phone=models.CharField(max_length=30,blank=True); job_title=models.CharField(max_length=120,blank=True); organization=models.ForeignKey('organizations.OrganizationUnit',on_delete=models.SET_NULL,null=True,blank=True,related_name='users'); must_change_password=models.BooleanField(default=False)
class Role(models.Model):
 """Class: Role."""
 name=models.CharField(max_length=100,unique=True); description=models.TextField(blank=True); active=models.BooleanField(default=True); permissions=models.ManyToManyField('auth.Permission',blank=True)
 """Handle str."""
 def __str__(self): return self.name
class UserRole(models.Model):
 """Class: UserRole."""
 user=models.ForeignKey(User,on_delete=models.CASCADE,related_name='role_assignments'); role=models.ForeignKey(Role,on_delete=models.CASCADE); organization=models.ForeignKey('organizations.OrganizationUnit',on_delete=models.SET_NULL,null=True,blank=True); active=models.BooleanField(default=True)
 """Class: Meta."""
 class Meta: unique_together=('user','role','organization')
