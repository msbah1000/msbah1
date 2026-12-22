"""Module: seed cash planning.
"""
from django.core.management.base import BaseCommand
from system_admin.models import SystemSetting

class Command(BaseCommand):
    """Command."""
    def handle(self, *args, **options):
        """handle."""
        defaults = {
            "CASH.MINIMUM_BUFFER_PERCENT":"5",
            "CASH.PAYROLL_PROTECTED":"true",
            "CASH.DEBT_SERVICE_PROTECTED":"true",
            "CASH.REQUIRE_QUARTERLY_PLAN":"true",
            "CASH.REQUIRE_MONTHLY_RELEASE":"true",
        }
        for key,value in defaults.items():
            SystemSetting.objects.get_or_create(key=key, defaults={"value":value})
        self.stdout.write(self.style.SUCCESS("Cash planning settings loaded."))
