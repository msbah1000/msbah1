"""Module: urls.
"""
from django.urls import path
from . import views
app_name='hrmis'
urlpatterns=[
path('',views.dashboard,name='dashboard'),
path('grades/',views.grade_list,name='grade_list'),path('grades/new/',views.grade_create,name='grade_create'),
path('jobs/',views.job_list,name='job_list'),path('jobs/new/',views.job_create,name='job_create'),
path('posts/',views.post_list,name='post_list'),path('posts/new/',views.post_create,name='post_create'),
path('personnel/',views.profile_list,name='profile_list'),path('personnel/new/',views.profile_create,name='profile_create'),
path('recruitment/',views.recruitment_list,name='recruitment_list'),path('recruitment/new/',views.recruitment_create,name='recruitment_create'),
path('applications/',views.application_list,name='application_list'),path('applications/new/',views.application_create,name='application_create'),
path('leave/',views.leave_list,name='leave_list'),path('leave/new/',views.leave_create,name='leave_create'),path('leave/<int:pk>/approve/',views.leave_approve,name='leave_approve'),
path('attendance/',views.attendance_list,name='attendance_list'),path('attendance/new/',views.attendance_create,name='attendance_create'),
path('performance/',views.performance_list,name='performance_list'),path('performance/new/',views.performance_create,name='performance_create'),
path('training/',views.training_list,name='training_list'),path('training/new/',views.training_create,name='training_create'),
path('training-nominations/',views.nomination_list,name='nomination_list'),path('training-nominations/new/',views.nomination_create,name='nomination_create'),
path('actions/',views.action_list,name='action_list'),path('actions/new/',views.action_create,name='action_create'),path('actions/<int:pk>/implement/',views.action_implement,name='action_implement'),
path('disciplinary/',views.disciplinary_list,name='disciplinary_list'),path('disciplinary/new/',views.disciplinary_create,name='disciplinary_create'),
path('grievances/',views.grievance_list,name='grievance_list'),path('grievances/new/',views.grievance_create,name='grievance_create'),
path('succession/',views.succession_list,name='succession_list'),path('succession/new/',views.succession_create,name='succession_create'),
path('separations/',views.separation_list,name='separation_list'),path('separations/new/',views.separation_create,name='separation_create'),
]
