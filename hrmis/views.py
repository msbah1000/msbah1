"""Module: views."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404,redirect,render
from core.tenancy import tenant_model
from .forms import *
from .models import *
from .services import _seq, fill_establishment_post, approve_leave, implement_personnel_action, process_separation

def emp_qs(model,request,field='employee__organization'):
    """Handle emp qs."""
    return tenant_model(model,request.user,organization_field=field)

@login_required
def dashboard(request):
    """Handle dashboard."""
    posts=tenant_model(EstablishmentPost,request.user,organization_field='organization')
    personnel=tenant_model(PersonnelProfile,request.user,organization_field='employee__organization')
    return render(request,'hrmis/dashboard.html',{
        'posts':posts.count(),'vacancies':sum((x.vacancies for x in posts),0),'personnel':personnel.filter(status='active').count(),
        'recruitments':tenant_model(RecruitmentRequest,request.user,organization_field='post__organization').exclude(status__in=['filled','cancelled']).count(),
        'leave_pending':emp_qs(LeaveRequest,request).filter(status='submitted').count(),
        'disciplinary_open':emp_qs(DisciplinaryCase,request).exclude(status='closed').count(),
        'training_cost':emp_qs(TrainingRecord,request).aggregate(v=Sum('cost'))['v'] or 0,
        'appraisals_pending':emp_qs(PerformanceAppraisal,request).exclude(status='final').count(),
    })

def _save(request,form_cls,title,redirect_name,setup=None):
    """Handle save."""
    form=form_cls(request.POST or None,request.FILES or None)
    if form.is_valid():
        item=form.save(commit=False)
        if setup: setup(item)
        item.full_clean(); item.save(); messages.success(request,f'{title} saved.'); return redirect(redirect_name)
    return render(request,'hrmis/simple_form.html',{'form':form,'title':title})

@login_required
def grade_list(request): return render(request,'hrmis/grade_list.html',{'items':Grade.objects.all()})
@login_required
def grade_create(request): return _save(request,GradeForm,'Grade','hrmis:grade_list')
@login_required
def job_list(request): return render(request,'hrmis/job_list.html',{'items':JobTitle.objects.all()})
@login_required
def job_create(request): return _save(request,JobTitleForm,'Job Title','hrmis:job_list')
@login_required
def post_list(request): return render(request,'hrmis/post_list.html',{'items':tenant_model(EstablishmentPost,request.user,organization_field='organization')})
@login_required
def post_create(request): return _save(request,EstablishmentPostForm,'Establishment Post','hrmis:post_list')
@login_required
def profile_list(request): return render(request,'hrmis/profile_list.html',{'items':emp_qs(PersonnelProfile,request)})
@login_required
def profile_create(request):
    """Handle profile create."""
    form=PersonnelProfileForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False)
        if item.employee.organization_id != request.user.organization_id and not request.user.is_superuser:
            form.add_error(None,'Employee must belong to your MDA/BE.')
        else:
            try: fill_establishment_post(item); item.save(); messages.success(request,'Personnel profile created.'); return redirect('hrmis:profile_list')
            except Exception as e: form.add_error(None,str(e))
    return render(request,'hrmis/simple_form.html',{'form':form,'title':'Personnel Profile'})
@login_required
def recruitment_list(request): return render(request,'hrmis/recruitment_list.html',{'items':tenant_model(RecruitmentRequest,request.user,organization_field='post__organization')})
@login_required
def recruitment_create(request): return _save(request,RecruitmentRequestForm,'Recruitment Request','hrmis:recruitment_list',lambda x:(setattr(x,'reference',_seq('REC')),setattr(x,'requested_by',request.user),setattr(x,'status','submitted')))
@login_required
def application_list(request): return render(request,'hrmis/application_list.html',{'items':tenant_model(JobApplication,request.user,organization_field='recruitment__post__organization')})
@login_required
def application_create(request): return _save(request,JobApplicationForm,'Job Application','hrmis:application_list',lambda x:setattr(x,'reference',_seq('APP')))
@login_required
def leave_list(request): return render(request,'hrmis/leave_list.html',{'items':emp_qs(LeaveRequest,request)})
@login_required
def leave_create(request): return _save(request,LeaveRequestForm,'Leave Request','hrmis:leave_list',lambda x:(setattr(x,'reference',_seq('LEV')),setattr(x,'requested_by',request.user),setattr(x,'status','submitted')))
@login_required
def leave_approve(request,pk):
    """Handle leave approve."""
    item=get_object_or_404(emp_qs(LeaveRequest,request),pk=pk)
    if request.method=='POST':
        try: approve_leave(item,request.user); messages.success(request,'Leave approved.')
        except Exception as e: messages.error(request,str(e))
    return redirect('hrmis:leave_list')
@login_required
def attendance_list(request): return render(request,'hrmis/attendance_list.html',{'items':emp_qs(AttendanceRecord,request)[:500]})
@login_required
def attendance_create(request): return _save(request,AttendanceRecordForm,'Attendance Record','hrmis:attendance_list')
@login_required
def performance_list(request): return render(request,'hrmis/performance_list.html',{'items':emp_qs(PerformanceAppraisal,request)})
@login_required
def performance_create(request): return _save(request,PerformanceAppraisalForm,'Performance Appraisal','hrmis:performance_list',lambda x:(setattr(x,'reference',_seq('PERF')),x.calculate_overall()))
@login_required
def training_list(request): return render(request,'hrmis/training_list.html',{'items':emp_qs(TrainingRecord,request)})
@login_required
def training_create(request): return _save(request,TrainingRecordForm,'Training Record','hrmis:training_list',lambda x:setattr(x,'reference',_seq('TRN')))
@login_required
def nomination_list(request): return render(request,'hrmis/nomination_list.html',{'items':emp_qs(TrainingNomination,request)})
@login_required
def nomination_create(request): return _save(request,TrainingNominationForm,'Training Nomination','hrmis:nomination_list',lambda x:setattr(x,'reference',_seq('TNOM')))
@login_required
def action_list(request): return render(request,'hrmis/action_list.html',{'items':emp_qs(PersonnelAction,request)})
@login_required
def action_create(request): return _save(request,PersonnelActionForm,'Personnel Action','hrmis:action_list',lambda x:setattr(x,'reference',_seq('PACT')))
@login_required
def action_implement(request,pk):
    """Handle action implement."""
    item=get_object_or_404(emp_qs(PersonnelAction,request),pk=pk)
    if request.method=='POST':
        try: implement_personnel_action(item,request.user); messages.success(request,'Personnel action implemented.')
        except Exception as e: messages.error(request,str(e))
    return redirect('hrmis:action_list')
@login_required
def disciplinary_list(request): return render(request,'hrmis/disciplinary_list.html',{'items':emp_qs(DisciplinaryCase,request)})
@login_required
def disciplinary_create(request): return _save(request,DisciplinaryCaseForm,'Disciplinary Case','hrmis:disciplinary_list',lambda x:(setattr(x,'reference',_seq('DISC')),setattr(x,'created_by',request.user)))
@login_required
def grievance_list(request): return render(request,'hrmis/grievance_list.html',{'items':emp_qs(Grievance,request)})
@login_required
def grievance_create(request): return _save(request,GrievanceForm,'Employee Grievance','hrmis:grievance_list',lambda x:setattr(x,'reference',_seq('GRV')))
@login_required
def succession_list(request): return render(request,'hrmis/succession_list.html',{'items':tenant_model(SuccessionPlan,request.user,organization_field='post__organization')})
@login_required
def succession_create(request): return _save(request,SuccessionPlanForm,'Succession Plan','hrmis:succession_list')
@login_required
def separation_list(request): return render(request,'hrmis/separation_list.html',{'items':emp_qs(Separation,request)})
@login_required
def separation_create(request):
    """Handle separation create."""
    form=SeparationForm(request.POST or None)
    if form.is_valid():
        item=form.save(commit=False); item.reference=_seq('SEP')
        try: process_separation(item,request.user); messages.success(request,'Separation processed.'); return redirect('hrmis:separation_list')
        except Exception as e: form.add_error(None,str(e))
    return render(request,'hrmis/simple_form.html',{'form':form,'title':'Employee Separation'})
