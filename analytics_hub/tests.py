"""Module: tests.
"""
from datetime import date
from decimal import Decimal
from django.test import TestCase
from accounts.models import User
from organizations.models import OrganizationUnit
from coa.models import Account
from ledger.models import FiscalYear,AccountingPeriod,JournalEntry,JournalLine
from analytics_hub.models import KPIModel
from analytics_hub.services import build_fiscal_snapshot

class AnalyticsHubTests(TestCase):
    """AnalyticsHubTests."""
    def setUp(self):
        """setUp."""
        self.org=OrganizationUnit.objects.create(code="BI39",name="BI Test MDA",unit_type="ministry",be_code="31")
        self.user=User.objects.create_user(username="bi39",password="Passw0rd!!",organization=self.org)
        self.fy=FiscalYear.objects.create(name="2039",start_date=date(2039,1,1),end_date=date(2039,12,31),is_current=True,is_closed=False)
        self.period=AccountingPeriod.objects.create(fiscal_year=self.fy,period_no=1,name="January",start_date=date(2039,1,1),end_date=date(2039,1,31),is_open=True)
        self.expense=Account.objects.create(code="539001",name="BI Expense",account_type="expense",posting_allowed=True)
        self.revenue=Account.objects.create(code="439001",name="BI Revenue",account_type="revenue",posting_allowed=True)
        KPIModel.objects.create(code="GL-DEBIT",name="Debit",kpi_type="financial")
        KPIModel.objects.create(code="GL-CREDIT",name="Credit",kpi_type="financial")
        KPIModel.objects.create(code="GL-DIFFERENCE",name="Difference",kpi_type="financial")
    def test_snapshot_uses_posted_journal_lines(self):
        """Test: snapshot uses posted journal lines."""
        j=JournalEntry.objects.create(reference="BI-J1",date=date(2039,1,5),period=self.period,description="BI Test",organization=self.org,status="approved",created_by=self.user,approved_by=self.user)
        JournalLine.objects.create(journal=j,account=self.expense,debit=Decimal("100"),credit=Decimal("0"))
        JournalLine.objects.create(journal=j,account=self.revenue,debit=Decimal("0"),credit=Decimal("100"))
        j.status="posted"; j.save(update_fields=["status"])
        snap=build_fiscal_snapshot(fiscal_year=self.fy,organization=self.org,user=self.user)
        self.assertEqual(snap.fiscal_rows.count(),2)
        results={x.kpi.code:x.value for x in snap.kpi_results.select_related("kpi")}
        self.assertEqual(results["GL-DEBIT"],Decimal("100"))
        self.assertEqual(results["GL-CREDIT"],Decimal("100"))
        self.assertEqual(results["GL-DIFFERENCE"],Decimal("0"))
