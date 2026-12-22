"""Module: seed contracts.
"""
from django.core.management.base import BaseCommand
from system_admin.models import SystemSetting

class Command(BaseCommand):
    """Command."""
    def handle(self,*args,**options):
        """handle."""
        defaults={
            "CONTRACT.REQUIRE_PERFORMANCE_GUARANTEE":"true",
            "CONTRACT.VARIATION_APPROVAL_REQUIRED":"true",
            "CONTRACT.EXTENSION_APPROVAL_REQUIRED":"true",
            "CONTRACT.PERFORMANCE_REVIEW_REQUIRED":"true",
            "CONTRACT.CLOSE_WITH_OPEN_CLAIMS":"false",
        }
        for key,value in defaults.items():
            SystemSetting.objects.get_or_create(key=key,defaults={"value":value})
        self.stdout.write(self.style.SUCCESS("Contract management settings loaded."))
