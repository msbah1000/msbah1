"""Module: forms."""
from django import forms
from .models import *
class GradeForm(forms.ModelForm):
    """Class: Meta."""
    """Class: GradeForm."""
    class Meta: model=Grade; fields='__all__'
class EstablishmentPostForm(forms.ModelForm):
    """Class: Meta."""
    """Class: EstablishmentPostForm."""
    class Meta: model=EstablishmentPost; fields='__all__'
class PersonnelProfileForm(forms.ModelForm):
    """Class: Meta."""
    """Class: PersonnelProfileForm."""
    class Meta: model=PersonnelProfile; fields='__all__'
class RecruitmentRequestForm(forms.ModelForm):
    """Class: Meta."""
    """Class: RecruitmentRequestForm."""
    class Meta: model=RecruitmentRequest; exclude=['reference','requested_by','approved_by','status','created_at']
class JobApplicationForm(forms.ModelForm):
    """Class: Meta."""
    """Class: JobApplicationForm."""
    class Meta: model=JobApplication; exclude=['reference']
class LeaveTypeForm(forms.ModelForm):
    """Class: Meta."""
    """Class: LeaveTypeForm."""
    class Meta: model=LeaveType; fields='__all__'
class LeaveRequestForm(forms.ModelForm):
    """Class: Meta."""
    """Class: LeaveRequestForm."""
    class Meta: model=LeaveRequest; exclude=['reference','status','requested_by','approved_by','created_at']
class PersonnelActionForm(forms.ModelForm):
    """Class: Meta."""
    """Class: PersonnelActionForm."""
    class Meta: model=PersonnelAction; exclude=['reference','status','approved_by']
class DisciplinaryCaseForm(forms.ModelForm):
    """Class: Meta."""
    """Class: DisciplinaryCaseForm."""
    class Meta: model=DisciplinaryCase; exclude=['reference','created_by']
class TrainingRecordForm(forms.ModelForm):
    """Class: Meta."""
    """Class: TrainingRecordForm."""
    class Meta: model=TrainingRecord; exclude=['reference']
class SeparationForm(forms.ModelForm):
    """Class: Meta."""
    """Class: SeparationForm."""
    class Meta: model=Separation; exclude=['reference','approved_by','created_at']
class JobTitleForm(forms.ModelForm):
    """Class: Meta."""
    """Class: JobTitleForm."""
    class Meta: model=JobTitle; fields='__all__'
class EmployeeDocumentForm(forms.ModelForm):
    """Class: Meta."""
    """Class: EmployeeDocumentForm."""
    class Meta: model=EmployeeDocument; exclude=['uploaded_by','uploaded_at']
class AttendanceRecordForm(forms.ModelForm):
    """Class: Meta."""
    """Class: AttendanceRecordForm."""
    class Meta: model=AttendanceRecord; fields='__all__'
class TimesheetForm(forms.ModelForm):
    """Class: Meta."""
    """Class: TimesheetForm."""
    class Meta: model=Timesheet; exclude=['status','approved_by']
class PerformanceCycleForm(forms.ModelForm):
    """Class: Meta."""
    """Class: PerformanceCycleForm."""
    class Meta: model=PerformanceCycle; fields='__all__'
class PerformanceAppraisalForm(forms.ModelForm):
    """Class: Meta."""
    """Class: PerformanceAppraisalForm."""
    class Meta: model=PerformanceAppraisal; exclude=['reference','overall_score','status']
class TrainingCourseForm(forms.ModelForm):
    """Class: Meta."""
    """Class: TrainingCourseForm."""
    class Meta: model=TrainingCourse; fields='__all__'
class TrainingNominationForm(forms.ModelForm):
    """Class: Meta."""
    """Class: TrainingNominationForm."""
    class Meta: model=TrainingNomination; exclude=['reference','status','approved_by']
class GrievanceForm(forms.ModelForm):
    """Class: Meta."""
    """Class: GrievanceForm."""
    class Meta: model=Grievance; exclude=['reference']
class SuccessionPlanForm(forms.ModelForm):
    """Class: Meta."""
    """Class: SuccessionPlanForm."""
    class Meta: model=SuccessionPlan; fields='__all__'
