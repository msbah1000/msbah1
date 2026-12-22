"""Module: views."""
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import get_object_or_404,redirect,render
from .models import OrganizationUnit
from .forms import OrganizationUnitForm
@login_required
def list_view(request): return render(request,'organizations/list.html',{'items':OrganizationUnit.objects.select_related('parent')})
@login_required
def form_view(request,pk=None):
 """Handle form view."""
 obj=get_object_or_404(OrganizationUnit,pk=pk) if pk else None; form=OrganizationUnitForm(request.POST or None,instance=obj)
 if form.is_valid(): form.save(); messages.success(request,'Organization unit saved.'); return redirect('organizations:list')
 return render(request,'organizations/form.html',{'form':form,'item':obj})
