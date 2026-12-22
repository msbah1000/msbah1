"""Module: seed gl configuration.
"""
from django.core.management.base import BaseCommand
from coa.models import Account
from ledger.models import PostingConfiguration

class Command(BaseCommand):
    """Command."""
    help="Create baseline AP/AR/Bank/tax control accounts and Government default posting configuration."

    def handle(self,*args,**options):
        """handle."""
        specs=[
            ("110000","Government Bank / Cash Control","asset"),
            ("120000","Accounts Receivable Control","asset"),
            ("130000","Input Tax / VAT Recoverable","asset"),
            ("210000","Accounts Payable Control","liability"),
            ("220000","Withholding Tax Payable","liability"),
            ("230000","Retention Payable","liability"),
            ("240000","Output Tax / VAT Payable","liability"),
        ]
        accounts={}
        for code,name,atype in specs:
            obj,_=Account.objects.get_or_create(
                code=code,
                defaults={"name":name,"account_type":atype,"posting_allowed":True,"is_control_account": code != "110000","allow_manual_posting": False if code != "110000" else True,"active":True}
            )
            accounts[code]=obj

        cfg=PostingConfiguration.objects.filter(organization__isnull=True).first()
        if not cfg:
            cfg=PostingConfiguration(organization=None)
        cfg.accounts_payable_account=accounts["210000"]
        cfg.accounts_receivable_account=accounts["120000"]
        cfg.input_tax_account=accounts["130000"]
        cfg.output_tax_account=accounts["240000"]
        cfg.withholding_tax_account=accounts["220000"]
        cfg.retention_payable_account=accounts["230000"]
        cfg.default_bank_account=accounts["110000"]
        cfg.active=True
        cfg.save()
        self.stdout.write(self.style.SUCCESS(
            "Baseline Government GL control accounts and posting configuration created. Review account codes before production."
        ))
