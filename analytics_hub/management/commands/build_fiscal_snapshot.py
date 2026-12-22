"""Module: build fiscal snapshot.
"""
from django.core.management.base import BaseCommand
from ledger.models import FiscalYear
from organizations.models import OrganizationUnit
from analytics_hub.services import build_fiscal_snapshot

class Command(BaseCommand):
    """Command."""
    help="Build a GIFMIS fiscal analytics snapshot."
    def add_arguments(self,parser):
        """add arguments."""
        parser.add_argument("--year",required=True)
        parser.add_argument("--be",required=False)
    def handle(self,*args,**opts):
        """handle."""
        fy=FiscalYear.objects.get(name=opts["year"])
        org=OrganizationUnit.objects.get(be_code=opts["be"]) if opts.get("be") else None
        snap=build_fiscal_snapshot(fiscal_year=fy,organization=org,user=None,snapshot_type="ad_hoc")
        self.stdout.write(self.style.SUCCESS(f"Snapshot created: {snap.reference}"))
