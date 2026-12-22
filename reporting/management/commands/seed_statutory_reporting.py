"""Module: seed statutory reporting.
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from coa.models import Account
from reporting.models import ReportDefinition,FinancialStatementLine,FinancialStatementAccountMap,ConsolidationGroup
from organizations.models import OrganizationUnit

class Command(BaseCommand):
    """Command."""
    help='Seed baseline statutory financial statement structure and Government consolidation group.'
    @transaction.atomic
    def handle(self,*args,**options):
        """handle."""
        reports=[
            ('SFP','Statement of Financial Position','financial'),('SFPERF','Statement of Financial Performance','financial'),
            ('CASHFLOW','Cash Flow Statement','financial'),('NETASSETS','Statement of Changes in Net Assets','financial'),
            ('BVA','Budget versus Actual','budget'),('APPROP','Appropriation Accounts','statutory'),('CGFS','Consolidated Government Financial Statements','statutory')]
        for code,name,typ in reports: ReportDefinition.objects.get_or_create(code=code,defaults={'name':name,'report_type':typ,'active':True})
        lines=[
            ('sfp','ASSET','Assets',10,1),('sfp','LIAB','Liabilities',20,-1),('sfp','NET','Net Assets / Equity',30,-1),
            ('sfp_perf','REV','Revenue',10,-1),('sfp_perf','EXP','Expenses',20,1),
            ('cashflow','OPER','Operating Activities',10,1),('cashflow','INV','Investing Activities',20,1),('cashflow','FIN','Financing Activities',30,1),
            ('netassets','EQUITY','Net Assets / Equity',10,-1),
            ('budget','BUDGET','Approved/Revised Budget',10,1),('appropriation','APPROP','Appropriation Accounts',10,1),
        ]
        objs={}
        for st,code,name,seq,sign in lines:
            obj,_=FinancialStatementLine.objects.get_or_create(statement_type=st,code=code,defaults={'name':name,'sequence':seq,'sign':sign,'active':True});objs[(st,code)]=obj
        for acct in Account.objects.filter(active=True):
            mappings=[]
            if acct.account_type=='asset': mappings.append(objs[('sfp','ASSET')])
            elif acct.account_type=='liability': mappings.append(objs[('sfp','LIAB')])
            elif acct.account_type=='equity': mappings.extend([objs[('sfp','NET')],objs[('netassets','EQUITY')]])
            elif acct.account_type=='revenue': mappings.append(objs[('sfp_perf','REV')])
            elif acct.account_type=='expense': mappings.append(objs[('sfp_perf','EXP')])
            cf=getattr(acct,'cash_flow_classification','none')
            if cf=='operating': mappings.append(objs[('cashflow','OPER')])
            elif cf=='investing': mappings.append(objs[('cashflow','INV')])
            elif cf=='financing': mappings.append(objs[('cashflow','FIN')])
            for line in mappings: FinancialStatementAccountMap.objects.get_or_create(line=line,account=acct,defaults={'include':True})
        group,_=ConsolidationGroup.objects.get_or_create(code='GOV-GMB',defaults={'name':'Government of The Gambia - Consolidated Government','active':True})
        group.organizations.set(OrganizationUnit.objects.filter(active=True).exclude(be_code__isnull=True))
        self.stdout.write(self.style.SUCCESS('Statutory reporting structure, account mappings and Government consolidation group created. Review mappings before production.'))
