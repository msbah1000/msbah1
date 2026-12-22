"""Module: seed reports.
"""
from django.core.management.base import BaseCommand
from reporting.models import ReportDefinition

class Command(BaseCommand):
    """Command."""
    def handle(self, *args, **options):
        """handle."""
        rows = [
            ("TB","Trial Balance","financial"),
            ("SFP","Statement of Financial Performance","financial"),
            ("SOFP","Statement of Financial Position","financial"),
            ("BEX","Budget Execution Report","budget"),
            ("TRC","Treasury Cash Position","treasury"),
            ("REV","Revenue Performance Report","revenue"),
            ("PAY","Payroll Summary","payroll"),
            ("AST","Asset Register Summary","assets"),
            ("PRJ","Project Portfolio Report","projects"),
            ("DEBT","Public Debt Summary","debt"),
            ("ADV","Outstanding Advances Report","management"),
        ]
        for code,name,rtype in rows:
            ReportDefinition.objects.get_or_create(code=code, defaults={"name":name,"report_type":rtype})
        self.stdout.write(self.style.SUCCESS("Reporting definitions loaded."))
