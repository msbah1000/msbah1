"""Module: seed security.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from system_admin.models import RoleProfile, SystemSetting, UserSecurityProfile
from django.contrib.auth import get_user_model

class Command(BaseCommand):
    """Command."""
    def handle(self, *args, **options):
        """handle."""
        roles = [
            ("SYS-ADMIN","System Administrator"),
            ("BUD-MAKER","Budget Officer"),
            ("BUD-APP","Budget Approver"),
            ("PROC-MAKER","Procurement Officer"),
            ("PROC-APP","Procurement Approver"),
            ("AP-MAKER","Accounts Payable Officer"),
            ("AR-OFFICER","Accounts Receivable Officer"),
            ("AR-APP","Accounts Receivable Approver"),
            ("GL-OFFICER","General Ledger Officer"),
            ("GL-APP","General Ledger Approver"),
            ("AP-APP","Accounts Payable Approver"),
            ("MDA-PV-APP1","MDA Voucher Approver 1"),
            ("MDA-PV-APP2","MDA Voucher Approver 2"),
            ("AGD-PV-APP1","AGD Voucher Approver 1"),
            ("AGD-PV-APP2","AGD Voucher Approver 2"),
            ("AGD-PAYMENT","AGD Payment Officer"),
            ("TREASURY","Treasury Officer"),
            ("TREASURY-CASH","Treasury Cash Manager"),
            ("TREASURY-BATCH-APP","Treasury Payment Batch Approver"),
            ("TREASURY-RELEASE","Treasury Payment Release Officer"),
            ("BANK-REC-PREP","Bank Reconciliation Preparer"),
            ("BANK-REC-REV","Bank Reconciliation Reviewer"),
            ("BANK-REC-APP","Bank Reconciliation Approver"),
            ("PAYROLL","Payroll Officer"),
            ("AUDITOR","Internal Auditor"),
            ("EXEC","Executive Viewer"),
        ]
        for code,name in roles:
            group, _ = Group.objects.get_or_create(name=name)
            RoleProfile.objects.get_or_create(code=code, defaults={"name":name,"django_group":group})
        settings = {
            "SECURITY.SESSION_TIMEOUT_MINUTES":"30",
            "SECURITY.MFA_REQUIRED_FOR_PRIVILEGED":"true",
            "SECURITY.MAX_FAILED_LOGINS":"5",
            "SYSTEM.DEFAULT_CURRENCY":"GMD",
            "SYSTEM.COUNTRY":"The Gambia",
            "SYSTEM.ENVIRONMENT":"development",
        }
        for key,value in settings.items():
            SystemSetting.objects.get_or_create(key=key, defaults={"value":value})
        User = get_user_model()
        for user in User.objects.all():
            UserSecurityProfile.objects.get_or_create(user=user)
        self.stdout.write(self.style.SUCCESS("Security roles and baseline settings loaded."))
