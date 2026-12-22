"""Module: seed revenue admin.
"""
from django.core.management.base import BaseCommand
from system_admin.models import SystemSetting
class Command(BaseCommand):
    """Command."""
    def handle(self,*args,**options):
        """handle."""
        defaults={"REVENUE.ARREARS_AGING_ENABLED":"true","REVENUE.BANK_RECONCILIATION_REQUIRED":"true","REVENUE.REFUND_APPROVAL_REQUIRED":"true","REVENUE.EXEMPTION_APPROVAL_REQUIRED":"true","REVENUE.CUSTOMS_INTEGRATION_MODE":"manual"}
        for key,value in defaults.items():
            SystemSetting.objects.get_or_create(key=key,defaults={"value":value})
        self.stdout.write(self.style.SUCCESS("Revenue administration settings loaded."))
