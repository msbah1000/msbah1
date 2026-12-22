"""Module: seed audit rules.
"""
from django.core.management.base import BaseCommand
from audit_compliance.models import AnomalyRule

class Command(BaseCommand):
    """Command."""
    def handle(self, *args, **options):
        """handle."""
        rules = [
            ("DUP-INV","Duplicate Supplier Invoice","duplicate_supplier_invoice",None),
            ("DUP-BANK","Duplicate Payroll Bank Account","duplicate_bank_account",None),
            ("LARGE-PAY","Large Payment Voucher","large_payment",1000000),
            ("OVER-BUDGET","Failed Budget Control","over_budget_attempt",None),
            ("REPEAT-FAIL","Repeated Budget Control Failures","repeated_failed_controls",None),
            ("OVERDUE-ADV","Overdue Staff Advance","overdue_advance",None),
            ("MAN-JV","Manual Journal Review","manual_journal",None),
        ]
        for code,name,rtype,threshold in rules:
            AnomalyRule.objects.get_or_create(
                code=code,
                defaults={"name":name,"rule_type":rtype,"threshold_amount":threshold,"enabled":True}
            )
        self.stdout.write(self.style.SUCCESS("Audit anomaly rules loaded."))
