"""Module: seed analytics hub.
"""
from django.core.management.base import BaseCommand
from analytics_hub.models import KPIModel,DashboardDefinition

class Command(BaseCommand):
    """Command."""
    help="Seed baseline GIFMIS fiscal analytics KPIs and dashboards."
    def handle(self,*args,**options):
        """handle."""
        specs=[
            ("GL-DEBIT","General Ledger Total Debit","financial","GMD"),
            ("GL-CREDIT","General Ledger Total Credit","financial","GMD"),
            ("GL-DIFFERENCE","General Ledger Balance Difference","financial","GMD"),
            ("BUDGET-EXEC","Budget Execution Rate","budget","percent"),
            ("REVENUE-PERF","Revenue Performance","revenue","percent"),
            ("CASH-AVAILABLE","Available Treasury Cash","treasury","GMD"),
            ("UNRECONCILED","Unreconciled Bank Items","treasury","number"),
            ("PAYROLL-COST","Payroll Cost","payroll","GMD"),
            ("DEBT-STOCK","Government Debt Stock","debt","GMD"),
        ]
        objs=[]
        for code,name,ktype,unit in specs:
            obj,_=KPIModel.objects.get_or_create(code=code,defaults={"name":name,"kpi_type":ktype,"unit":unit,"active":True})
            objs.append(obj)
        dash,_=DashboardDefinition.objects.get_or_create(code="EXEC-GOV",defaults={"name":"Government Executive Fiscal Dashboard","audience":"executive","description":"Government-wide executive fiscal overview.","active":True})
        dash.kpis.set(objs)
        self.stdout.write(self.style.SUCCESS("Baseline fiscal analytics configuration created."))
