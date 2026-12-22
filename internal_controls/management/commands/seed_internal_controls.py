"""Module: seed internal controls.
"""
from django.core.management.base import BaseCommand
from internal_controls.models import ControlRule, SegregationOfDutiesRule

class Command(BaseCommand):
    """Command."""
    help = "Seed baseline GIFMIS internal control and segregation-of-duties rules."

    def handle(self, *args, **options):
        """handle."""
        controls = [
            ("SOD-PV-01","Payment Voucher Preparer vs MDA Approver 1","sod","payables","payment_voucher","block"),
            ("SOD-PV-02","MDA Approver 1 vs MDA Approver 2","sod","payables","payment_voucher","block"),
            ("SOD-PV-03","MDA Approver 2 vs AGD Approver 1","sod","payables","payment_voucher","block"),
            ("SOD-PV-04","AGD Approver 1 vs AGD Approver 2","sod","payables","payment_voucher","block"),
            ("SOD-TREAS-01","Treasury Batch Preparer vs Approver","sod","treasury","payment_batch","block"),
            ("SOD-REC-01","Bank Reconciliation Preparer vs Reviewer","sod","treasury","bank_reconciliation","block"),
            ("SOD-REC-02","Bank Reconciliation Reviewer vs Final Approver","sod","treasury","bank_reconciliation","block"),
            ("CTRL-PERIOD-01","Posting to Closed Period","period","ledger","journal","block"),
            ("CTRL-DUPINV-01","Duplicate Supplier Invoice","duplicate","payables","supplier_invoice","exception"),
            ("CTRL-BUDGET-01","Insufficient Available Budget","budget","budget","expenditure","block"),
            ("CTRL-CROSSBE-01","Unauthorized Cross-BE Access","security","security","tenant_access","block"),
        ]
        for code,name,rtype,module,tx,severity in controls:
            ControlRule.objects.get_or_create(
                code=code,
                defaults={
                    "name":name,"rule_type":rtype,"module":module,
                    "transaction_type":tx,"severity":severity,"active":True,
                }
            )

        sod = [
            ("PV-PREP-MDA1","Voucher Preparer / MDA Approver 1","payables","payment_voucher","preparer","mda_approver_1"),
            ("PV-MDA1-MDA2","MDA Approver 1 / MDA Approver 2","payables","payment_voucher","mda_approver_1","mda_approver_2"),
            ("PV-MDA2-AGD1","MDA Approver 2 / AGD Approver 1","payables","payment_voucher","mda_approver_2","agd_approver_1"),
            ("PV-AGD1-AGD2","AGD Approver 1 / AGD Approver 2","payables","payment_voucher","agd_approver_1","agd_approver_2"),
            ("TB-PREP-APP","Treasury Batch Preparer / Approver","treasury","payment_batch","preparer","approver"),
            ("BR-PREP-REV","Bank Reconciliation Preparer / Reviewer","treasury","bank_reconciliation","preparer","reviewer"),
            ("BR-REV-APP","Bank Reconciliation Reviewer / Final Approver","treasury","bank_reconciliation","reviewer","approver"),
        ]
        for code,name,module,tx,r1,r2 in sod:
            SegregationOfDutiesRule.objects.get_or_create(
                code=code,
                defaults={
                    "name":name,"module":module,"transaction_type":tx,
                    "first_role":r1,"second_role":r2,
                    "same_user_forbidden":True,"active":True,
                }
            )

        self.stdout.write(self.style.SUCCESS("Baseline internal control rules created."))
