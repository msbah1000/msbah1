"""Module: seed phase36 controls.
"""
from django.core.management.base import BaseCommand
from internal_controls.models import ControlRule, SegregationOfDutiesRule

class Command(BaseCommand):
    """Command."""
    help = "Seed Phase 36 live-enforcement and continuous-monitoring controls."

    def handle(self, *args, **options):
        """handle."""
        controls = [
            ("CTRL-BANKREC-01", "Unmatched Bank Transaction", "reconciliation", "treasury", "bank_reconciliation", "exception"),
            ("CTRL-PAYSETTLE-01", "Released Payment Awaiting Confirmation", "workflow", "treasury", "payment_settlement", "warning"),
            ("CTRL-JOURNAL-SOD", "Journal Preparer / Approver", "sod", "ledger", "journal", "block"),
            ("CTRL-JOURNAL-POST", "Journal Approver / Poster", "sod", "ledger", "journal", "block"),
            ("CTRL-TREAS-RELEASE", "Treasury Approver / Releaser", "sod", "treasury", "payment_batch", "block"),
        ]
        for code,name,rtype,module,tx,severity in controls:
            ControlRule.objects.get_or_create(
                code=code,
                defaults={
                    "name":name, "rule_type":rtype, "module":module,
                    "transaction_type":tx, "severity":severity, "active":True
                }
            )

        sod = [
            ("JV-PREP-APP", "Journal Preparer / Approver", "ledger", "journal", "preparer", "approver"),
            ("JV-APP-POST", "Journal Approver / Poster", "ledger", "journal", "approver", "poster"),
            ("TB-APP-REL", "Treasury Batch Approver / Releaser", "treasury", "payment_batch", "approver", "releaser"),
        ]
        for code,name,module,tx,r1,r2 in sod:
            SegregationOfDutiesRule.objects.get_or_create(
                code=code,
                defaults={
                    "name":name, "module":module, "transaction_type":tx,
                    "first_role":r1, "second_role":r2,
                    "same_user_forbidden":True, "active":True,
                }
            )
        self.stdout.write(self.style.SUCCESS("Phase 36 live control rules created."))
