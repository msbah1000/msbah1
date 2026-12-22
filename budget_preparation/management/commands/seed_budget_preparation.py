"""Module: seed budget preparation.
"""
from django.core.management.base import BaseCommand
from system_admin.models import SystemSetting

class Command(BaseCommand):
    """Command."""
    def handle(self, *args, **options):
        """handle."""
        defaults = {
            "BUDGET.MTEF_YEARS":"3",
            "BUDGET.CEILING_TOLERANCE_PERCENT":"0",
            "BUDGET.REQUIRE_PROGRAMME_JUSTIFICATION":"true",
            "BUDGET.SUPPLEMENTARY_REQUIRES_APPROVAL":"true",
            "BUDGET.VIREMENT_REQUIRES_APPROVAL":"true",
        }
        for key,value in defaults.items():
            SystemSetting.objects.get_or_create(key=key, defaults={"value":value})
        self.stdout.write(self.style.SUCCESS("Budget preparation settings loaded."))
