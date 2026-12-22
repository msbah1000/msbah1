"""Module: check portal.
"""
from django.core.management.base import BaseCommand
from django.urls import reverse

class Command(BaseCommand):
    """Command."""
    def handle(self, *args, **options):
        """handle."""
        routes = [
            "portal:dashboard","portal:search","budget:dashboard","commitments:dashboard",
            "procurement:dashboard","payables:dashboard","treasury:dashboard","revenue:dashboard",
            "payroll:dashboard","assets:dashboard","projects:dashboard","debt:dashboard",
            "advances:dashboard","reporting:dashboard","audit_compliance:dashboard",
            "system_admin:dashboard",
        ]
        for name in routes:
            reverse(name)
        self.stdout.write(self.style.SUCCESS(f"Portal route check passed for {len(routes)} routes."))
