"""Module: seed budget.
"""
from django.core.management.base import BaseCommand
from accounts.models import User
from organizations.models import OrganizationUnit
from coa.models import Account, AccountingDimension
from ledger.models import FiscalYear
from budget.models import Programme, BudgetVersion, BudgetCeiling, BudgetLine

class Command(BaseCommand):
    """Command."""
    help = "Load sample Phase 2 budget configuration"

    def handle(self, *args, **options):
        """handle."""
        fy = FiscalYear.objects.get(name="2026")
        org = OrganizationUnit.objects.get(code="MOFEA")
        user = User.objects.filter(is_superuser=True).first() or User.objects.first()
        if not user:
            self.stdout.write(self.style.WARNING("Create a user first, then rerun seed_budget."))
            return

        programme, _ = Programme.objects.get_or_create(code="MOFEA-001", defaults={"name":"Public Financial Management", "organization":org})
        fund, _ = AccountingDimension.objects.get_or_create(dimension_type="fund", code="CF", defaults={"name":"Consolidated Fund"})
        source, _ = AccountingDimension.objects.get_or_create(dimension_type="funding_source", code="GOV", defaults={"name":"Government of The Gambia"})
        version, _ = BudgetVersion.objects.get_or_create(fiscal_year=fy, name="Approved Budget 2026", defaults={"version_type":"approved", "status":"approved", "created_by":user})
        expense = Account.objects.get(code="510000")
        BudgetCeiling.objects.get_or_create(fiscal_year=fy, organization=org, account=expense, programme=programme, defaults={"amount":10000000})
        BudgetLine.objects.get_or_create(version=version, organization=org, programme=programme, account=expense, fund=fund, funding_source=source, defaults={"description":"Use of goods and services", "proposed_amount":8500000, "approved_amount":8000000})
        self.stdout.write(self.style.SUCCESS("Phase 2 budget sample data loaded."))
