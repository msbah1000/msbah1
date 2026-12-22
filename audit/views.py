"""Module: views."""
from django.contrib.auth.decorators import login_required,user_passes_test
from django.shortcuts import render
from .models import AuditLog
@login_required
@user_passes_test(lambda u:u.is_staff)
def list_view(request): return render(request,'audit/list.html',{'items':AuditLog.objects.select_related('user')[:500]})
