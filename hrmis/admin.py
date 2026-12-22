"""Module: admin.
"""
from django.contrib import admin
from .models import *
for m in [Grade,EstablishmentPost,PersonnelProfile,RecruitmentRequest,JobApplication,LeaveType,LeaveRequest,LeaveBalance,PersonnelAction,DisciplinaryCase,TrainingRecord,Separation,JobTitle,EmployeeDocument,Dependant,EmployeeBankDetail,OnboardingChecklist,AttendanceRecord,Timesheet,PerformanceCycle,PerformanceAppraisal,PerformanceObjective,TrainingCourse,TrainingNomination,Grievance,SuccessionPlan,HRCaseNote]:
    try: admin.site.register(m)
    except admin.sites.AlreadyRegistered: pass
