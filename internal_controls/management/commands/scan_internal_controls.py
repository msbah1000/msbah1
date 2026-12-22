"""Module: scan internal controls.
"""
from django.core.management.base import BaseCommand
from internal_controls.monitoring import run_control_scan

class Command(BaseCommand):
    """Command."""
    help = "Run GIFMIS continuous-control monitoring scans."

    def handle(self, *args, **options):
        """handle."""
        result = run_control_scan()
        self.stdout.write("GIFMIS Continuous Control Scan")
        self.stdout.write("=" * 40)
        for key, value in result.items():
            self.stdout.write(f"{key}: {value}")
        self.stdout.write(self.style.SUCCESS("Control scan completed."))
