"""Module: seed access governance.
"""
from django.core.management.base import BaseCommand
from access_governance.models import AccessPolicy

class Command(BaseCommand):
    """Command."""
    help = "Seed baseline GIFMIS identity and access governance policies."

    def handle(self, *args, **options):
        """handle."""
        AccessPolicy.objects.get_or_create(
            code="GIFMIS-BASE-ACCESS",
            defaults={
                "name":"GIFMIS Baseline Access Policy",
                "description":"Baseline identity, MFA, tenant and privileged-access controls.",
                "require_mfa":True,
                "prohibit_shared_accounts":True,
                "prohibit_cross_be_assignment":True,
                "max_privileged_access_hours":8,
                "inactivity_days_before_review":90,
                "active":True,
            }
        )
        self.stdout.write(self.style.SUCCESS("Baseline access governance policy created."))
