"""Module: seed hrmis.
"""
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from system_admin.models import SystemSetting
from hrmis.models import LeaveType
class Command(BaseCommand):
    """Command."""
    def handle(self,*args,**options):
        """handle."""
        for code,name,days,paid,attachment in [('ANNUAL','Annual Leave',30,True,False),('SICK','Sick Leave',14,True,True),('MAT','Maternity Leave',90,True,True),('PAT','Paternity Leave',10,True,True),('COMP','Compassionate Leave',5,True,False),('STUDY','Study Leave',0,True,True),('UNPAID','Unpaid Leave',0,False,False)]:
            LeaveType.objects.get_or_create(code=code,defaults={'name':name,'annual_entitlement_days':days,'paid':paid,'requires_attachment':attachment})
        for name in ['MDA HR Administrator','MDA HR Officer','MDA HR Approver','MDA Recruitment Officer','MDA Leave Approver','MDA Performance Manager','MDA Training Officer','MDA Employee Relations Officer','Central HR Oversight']:
            Group.objects.get_or_create(name=name)
        for key,value in {'HR.ESTABLISHMENT_CONTROL':'true','HR.RECRUITMENT_APPROVAL_REQUIRED':'true','HR.LEAVE_APPROVAL_REQUIRED':'true','HR.PAYROLL_POST_REQUIRED':'true','HR.MULTI_TENANT_BE_ISOLATION':'true','HR.ATTENDANCE_ENABLED':'true','HR.PERFORMANCE_ENABLED':'true','HR.SUCCESSION_ENABLED':'true','HR.DOCUMENT_MANAGEMENT_ENABLED':'true'}.items():
            SystemSetting.objects.get_or_create(key=key,defaults={'value':value})
        self.stdout.write(self.style.SUCCESS('Full HRMIS settings, leave types and roles loaded.'))
