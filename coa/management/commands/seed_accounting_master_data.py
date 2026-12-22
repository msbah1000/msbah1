"""Module: seed accounting master data.
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from coa.models import AccountingDimension
from organizations.models import OrganizationUnit


class Command(BaseCommand):
    """Command."""
    help = (
        "Populate baseline GIFMIS Government accounting classifications: funds, "
        "programmes, projects, functions, economic classifications, funding "
        "sources, locations, cost centres, counterparties and activities."
    )

    def add_arguments(self, parser):
        """add arguments."""
        parser.add_argument(
            "--reset-baseline",
            action="store_true",
            help="Update existing baseline records if they already exist.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        """handle."""
        update_existing = options["reset_baseline"]

        government_dimensions = {
            "fund": [
                ("GF", "General Fund"),
                ("CF", "Consolidated Fund"),
                ("DF", "Development Fund"),
                ("TF", "Trust / Special Fund"),
                ("PF", "Project Fund"),
            ],
            "programme": [
                ("GEN", "General Administration"),
                ("SERV", "Public Service Delivery"),
                ("DEV", "Development Programme"),
                ("CAP", "Capital Investment Programme"),
                ("SUP", "Support Services"),
            ],
            "subprogramme": [
                ("GEN-ADM", "General Administration"),
                ("GEN-FIN", "Finance and Accounts"),
                ("GEN-HR", "Human Resources"),
                ("GEN-ICT", "Information and Communication Technology"),
                ("GEN-PROC", "Procurement"),
            ],
            "project": [
                ("GEN-PROJ", "General / Non-specific Project"),
                ("CAP-PROJ", "Capital Project"),
                ("DEV-PROJ", "Development Project"),
                ("DON-PROJ", "Donor-funded Project"),
            ],
            "activity": [
                ("ADMIN", "Administration"),
                ("OPER", "Operations"),
                ("TRAIN", "Training and Capacity Development"),
                ("MAINT", "Maintenance"),
                ("PROC", "Procurement Activity"),
                ("CAPEX", "Capital Expenditure Activity"),
            ],
            "function": [
                ("GPS", "General Public Services"),
                ("DEF", "Defence"),
                ("PSO", "Public Order and Safety"),
                ("ECO", "Economic Affairs"),
                ("ENV", "Environmental Protection"),
                ("HOU", "Housing and Community Amenities"),
                ("HEA", "Health"),
                ("REC", "Recreation, Culture and Religion"),
                ("EDU", "Education"),
                ("SOC", "Social Protection"),
            ],
            "economic": [
                ("COMP", "Compensation of Employees"),
                ("GOODS", "Use of Goods and Services"),
                ("INT", "Interest"),
                ("SUB", "Subsidies"),
                ("GRANT", "Grants"),
                ("SOCBEN", "Social Benefits"),
                ("OTHCUR", "Other Recurrent Expenditure"),
                ("CAPASSET", "Acquisition of Non-financial Assets"),
                ("CAPTRF", "Capital Transfers"),
                ("FIN", "Financial Transactions"),
            ],
            "funding_source": [
                ("DOM", "Domestic Funding"),
                ("REV", "Government Revenue"),
                ("LOAN", "Loan Financing"),
                ("GRANT", "Grant Financing"),
                ("DONOR", "Donor / Development Partner"),
                ("EXT", "Other External Financing"),
            ],
            "location": [
                ("NAT", "National"),
                ("BAN", "Banjul"),
                ("KMC", "Kanifing Municipality"),
                ("WCR", "West Coast Region"),
                ("NBR", "North Bank Region"),
                ("LRR", "Lower River Region"),
                ("CRR", "Central River Region"),
                ("URR", "Upper River Region"),
            ],
            "counterparty": [
                ("NONE", "No Counterparty"),
                ("GOV", "Government Entity"),
                ("SUP", "Supplier / Vendor"),
                ("EMP", "Employee"),
                ("TAX", "Taxpayer / Revenue Payer"),
                ("DON", "Donor / Development Partner"),
                ("BANK", "Bank / Financial Institution"),
                ("SOE", "State-Owned Enterprise"),
                ("OTH", "Other Counterparty"),
            ],
        }

        created = 0
        updated = 0

        for dimension_type, values in government_dimensions.items():
            for code, name in values:
                obj, was_created = AccountingDimension.objects.get_or_create(
                    dimension_type=dimension_type,
                    code=code,
                    organization=None,
                    defaults={"name": name, "level": 1, "active": True},
                )
                if was_created:
                    created += 1
                elif update_existing:
                    changed = False
                    if obj.name != name:
                        obj.name = name
                        changed = True
                    if not obj.active:
                        obj.active = True
                        changed = True
                    if changed:
                        obj.save(update_fields=["name", "active"])
                        updated += 1

        for org in OrganizationUnit.objects.filter(active=True).exclude(be_code__isnull=True):
            be_code = org.be_code or org.code
            centre_values = [
                (f"{be_code}-MAIN", f"{org.name} - Main Cost Centre"),
                (f"{be_code}-FIN", f"{org.name} - Finance / Accounts"),
                (f"{be_code}-HR", f"{org.name} - Human Resources"),
                (f"{be_code}-PROC", f"{org.name} - Procurement"),
                (f"{be_code}-ICT", f"{org.name} - ICT"),
                (f"{be_code}-ADMIN", f"{org.name} - Administration"),
            ]
            # Government entity counterparty value used for inter-entity accounting.
            AccountingDimension.objects.get_or_create(
                dimension_type="counterparty",
                code=f"BE{be_code}",
                organization=None,
                defaults={"name": f"BE {be_code} - {org.name}", "level": 2, "active": True},
            )

            for code, name in centre_values:
                obj, was_created = AccountingDimension.objects.get_or_create(
                    dimension_type="cost_centre",
                    code=code,
                    organization=org,
                    defaults={"name": name, "level": 1, "active": True},
                )
                if was_created:
                    created += 1
                elif update_existing and obj.name != name:
                    obj.name = name
                    obj.active = True
                    obj.save(update_fields=["name", "active"])
                    updated += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Accounting master data ready. Created: {created}; Updated: {updated}."
            )
        )
        self.stdout.write(
            self.style.WARNING(
                "These are baseline technical classifications. Before production, "
                "review and replace/map them to the formally approved Government "
                "of The Gambia Chart of Accounts and budget classification."
            )
        )
