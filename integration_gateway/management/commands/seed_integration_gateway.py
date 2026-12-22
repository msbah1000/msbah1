"""Module: seed integration gateway.
"""
from django.core.management.base import BaseCommand
from integration_gateway.models import ExternalSystem

class Command(BaseCommand):
    """Command."""
    help = "Seed baseline GIFMIS external-system integration registry."

    def handle(self, *args, **options):
        """handle."""
        systems = [
            ("CBG", "Central Bank / Government Banking Gateway", "bank"),
            ("GRA", "Revenue / Tax Administration Gateway", "tax"),
            ("HRMIS", "Government HRMIS / Payroll Gateway", "hrmis"),
            ("GPPA", "Government Procurement Gateway", "procurement"),
            ("GOV-ID", "Government Identity Provider", "identity"),
            ("DEBT", "Debt Management Gateway", "debt"),
            ("DONOR", "Development Partner / Project Gateway", "project"),
        ]
        for code, name, stype in systems:
            ExternalSystem.objects.get_or_create(
                code=code,
                defaults={
                    "name":name,
                    "system_type":stype,
                    "status":"draft",
                    "supports_inbound":False,
                    "supports_outbound":True,
                }
            )
        self.stdout.write(self.style.SUCCESS(
            "Baseline integration-system registry created in DRAFT status."
        ))
