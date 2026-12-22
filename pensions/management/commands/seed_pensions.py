"""Module: seed pensions.
"""
from django.core.management.base import BaseCommand
from system_admin.models import SystemSetting

class Command(BaseCommand):
    """Command."""
    def handle(self,*args,**options):
        """handle."""
        defaults={
            "PENSION.DEFAULT_RETIREMENT_AGE":"60",
            "PENSION.MAKER_CHECKER_REQUIRED":"true",
            "PENSION.SURVIVOR_BENEFITS_ENABLED":"true",
            "PENSION.PAYROLL_APPROVAL_REQUIRED":"true",
            "PENSION.TREASURY_BATCH_REQUIRED":"true",
        }
        for key,value in defaults.items():
            SystemSetting.objects.get_or_create(key=key,defaults={"value":value})
        self.stdout.write(self.style.SUCCESS("Pension settings loaded."))
