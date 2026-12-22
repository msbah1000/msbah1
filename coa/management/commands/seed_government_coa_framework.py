"""Module: seed government coa framework.
"""
from datetime import date
from django.core.management.base import BaseCommand
from coa.models import (
    Account, AccountingDimension, ChartOfAccountsVersion,
    CodingBlockTemplate,
)

class Command(BaseCommand):
    """Command."""
    help = "Seed a baseline GIFMIS Government CoA framework for configuration/testing."

    def handle(self,*args,**options):
        """handle."""
        version,_=ChartOfAccountsVersion.objects.get_or_create(
            code="GIFMIS-BASE",
            defaults={
                "name":"GIFMIS Baseline Government Chart of Accounts",
                "effective_from":date(2026,1,1),
                "status":"draft",
                "description":"Baseline technical framework. Replace/map to the formally approved Government of The Gambia Chart of Accounts before production.",
            }
        )

        # These are technical baseline classes, not a representation that these
        # are the officially approved national account codes.
        account_specs=[
            ("100000","Assets","asset","debit",False,False),
            ("110000","Government Bank / Cash Control","asset","debit",True,False),
            ("120000","Accounts Receivable Control","asset","debit",True,False),
            ("130000","Tax / VAT Recoverable","asset","debit",True,False),
            ("200000","Liabilities","liability","credit",False,False),
            ("210000","Accounts Payable Control","liability","credit",True,False),
            ("220000","Withholding Tax Payable","liability","credit",True,False),
            ("230000","Retention Payable","liability","credit",True,False),
            ("240000","Output Tax / VAT Payable","liability","credit",True,False),
            ("300000","Net Assets / Equity","equity","credit",False,False),
            ("400000","Revenue","revenue","credit",False,True),
            ("500000","Expenditure","expense","debit",False,True),
        ]
        for code,name,atype,normal,control,manual in account_specs:
            obj,created=Account.objects.get_or_create(
                code=code,
                defaults={
                    "name":name,
                    "account_type":atype,
                    "normal_balance":normal,
                    "coa_version":version,
                    "posting_allowed":True,
                    "is_control_account":control,
                    "allow_manual_posting":manual,
                    "active":True,
                }
            )
            changed=False
            if control and not obj.is_control_account:
                obj.is_control_account=True; changed=True
            if control and obj.allow_manual_posting:
                obj.allow_manual_posting=False; changed=True
            if not obj.coa_version_id:
                obj.coa_version=version; changed=True
            if changed:
                obj.save()

        dims=[
            ("fund","GF","General Fund"),
            ("funding_source","DOM","Domestic Funding"),
            ("funding_source","EXT","External Funding"),
            ("location","NAT","National"),
            ("function","GEN","General Public Services"),
            ("economic","REC","Recurrent"),
            ("economic","DEV","Development / Capital"),
            ("counterparty","NONE","No Counterparty"),
        ]
        for dtype,code,name in dims:
            AccountingDimension.objects.get_or_create(
                dimension_type=dtype,code=code,organization=None,
                defaults={"name":name,"level":1,"active":True}
            )

        templates=[
            {
                "code":"GL-JOURNAL","name":"General Ledger Journal",
                "module":"ledger","transaction_type":"journal",
                "require_fund":True,"require_function":False,
                "require_economic":False,"require_cost_centre":False,
            },
            {
                "code":"BUDGET-LINE","name":"Budget Line Coding",
                "module":"budget","transaction_type":"budget_line",
                "require_fund":True,"require_function":True,
                "require_economic":True,"require_funding_source":True,
            },
            {
                "code":"AP-INVOICE","name":"Accounts Payable Invoice Coding",
                "module":"accounts_payable","transaction_type":"invoice",
                "require_fund":True,"require_economic":True,
                "require_funding_source":True,
            },
            {
                "code":"AR-INVOICE","name":"Accounts Receivable Invoice Coding",
                "module":"accounts_receivable","transaction_type":"invoice",
                "require_fund":True,
            },
        ]
        for spec in templates:
            code=spec.pop("code")
            CodingBlockTemplate.objects.get_or_create(code=code,defaults=spec)

        self.stdout.write(self.style.SUCCESS(
            "Baseline Government CoA framework created. It is a technical starter framework only; validate and map it to the formally approved national CoA before production."
        ))
