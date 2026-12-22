"""Module: seed gifmis."""
from datetime import date
from calendar import monthrange
from django.core.management.base import BaseCommand
from organizations.models import OrganizationUnit
from coa.models import Account
from ledger.models import FiscalYear,AccountingPeriod
class Command(BaseCommand):
 """Class: Command."""
 help='Load minimal GIFMIS sample configuration'
 def handle(self,*args,**options):
  """Handle handle."""
  gov,_=OrganizationUnit.objects.get_or_create(
   code='GOV',
   defaults={
    'name':'Government of The Gambia',
    'unit_type':'government',
    'be_code':'00',
    'is_payment_centre':True,
   },
  )
  if gov.be_code != '00' or not gov.is_payment_centre or not gov.active:
   gov.be_code='00'
   gov.is_payment_centre=True
   gov.active=True
   gov.save(update_fields=['be_code','is_payment_centre','active'])
  OrganizationUnit.objects.get_or_create(code='MOFEA',defaults={'name':'Ministry of Finance and Economic Affairs','unit_type':'ministry','parent':gov})
  for code,name,t in [('100000','Cash and Cash Equivalents','asset'),('110000','Bank Accounts','asset'),('200000','Accounts Payable','liability'),('300000','Accumulated Fund','equity'),('400000','Government Revenue','revenue'),('500000','Compensation of Employees','expense'),('510000','Use of Goods and Services','expense'),('520000','Capital Expenditure','expense')]: Account.objects.get_or_create(code=code,defaults={'name':name,'account_type':t})
  fy,_=FiscalYear.objects.get_or_create(name='2026',defaults={'start_date':date(2026,1,1),'end_date':date(2026,12,31),'is_current':True})
  for m in range(1,13): AccountingPeriod.objects.get_or_create(fiscal_year=fy,period_no=m,defaults={'name':date(2026,m,1).strftime('%B'),'start_date':date(2026,m,1),'end_date':date(2026,m,monthrange(2026,m)[1])})
  self.stdout.write(self.style.SUCCESS('GIFMIS Phase 1 seed data loaded.'))
