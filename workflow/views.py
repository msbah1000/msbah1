"""Module: views."""
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import ApprovalRequest
@login_required
def queue(request): return render(request,'workflow/queue.html',{'items':ApprovalRequest.objects.filter(assigned_to=request.user,status='pending')})
