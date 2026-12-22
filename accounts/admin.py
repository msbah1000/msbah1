"""Module: admin."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User,Role,UserRole
@admin.register(User)
class CustomUserAdmin(UserAdmin):
 """Class: CustomUserAdmin."""
 fieldsets=UserAdmin.fieldsets+(("GIFMIS",{'fields':('employee_number','phone','job_title','organization','must_change_password')}),)
admin.site.register(Role); admin.site.register(UserRole)
