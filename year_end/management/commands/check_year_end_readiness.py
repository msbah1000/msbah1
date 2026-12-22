"""Module: check year end readiness.
"""
from django.core.management.base import BaseCommand
from ledger.models import FiscalYear
from year_end.services import validate_fiscal_year_close

class Command(BaseCommand):
    """Command."""
    help = "Check GIFMIS fiscal-year closing readiness."

    def add_arguments(self, parser):
        """add arguments."""
        parser.add_argument("--year", required=True)

    def handle(self, *args, **opts):
        """handle."""
        fy = FiscalYear.objects.get(name=opts["year"])
        result = validate_fiscal_year_close(fy)
        self.stdout.write(f"GIFMIS Year-End Readiness — {fy}")
        for key, value in result.items():
            self.stdout.write(f"{key}: {value}")
        if result["passed"]:
            self.stdout.write(self.style.SUCCESS("Year-end core readiness checks passed."))
        else:
            self.stdout.write(self.style.WARNING("Year-end is NOT ready for final closure."))
