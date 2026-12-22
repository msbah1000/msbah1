"""Module: exec payroll.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear, AccountingPeriod
from payroll.models import PayrollRun
from payroll import services as psvc
from budget.models import BudgetVersion, BudgetLine


class Command(BaseCommand):
    """Command."""
    help = "Run an end-to-end payroll smoke test (calculate -> validate -> submit -> approve)."

    def add_arguments(self, parser):
        """add arguments."""
        parser.add_argument("--fy", type=str, default="2026", help="Fiscal year name.")
        parser.add_argument("--org", type=str, default="BE05", help="Organization code.")

    def handle(self, *args, **options):
        """handle."""
        fy_name = options["fy"]
        org_code = options["org"]

        admin = User.objects.filter(is_superuser=True).first()
        if not admin:
            self.stderr.write(self.style.ERROR("No superuser found."))
            return

        fy = FiscalYear.objects.get(name=fy_name)
        period = AccountingPeriod.objects.filter(fiscal_year=fy).order_by("start_date").first()
        org = OrganizationUnit.objects.get(code=org_code)
        ver = BudgetVersion.objects.filter(name="CBMS 2026 Import v1").first()
        line = BudgetLine.objects.filter(version=ver, organization=org, approved_amount__gt=0).order_by("-approved_amount").first()
        if not line:
            line = BudgetLine.objects.filter(version=ver, approved_amount__gt=0).order_by("-approved_amount").first()
        self.stdout.write(f"ORG {org.code} {org.name[:40]}")
        self.stdout.write(f"BUDGET LINE {line.id} {line.organization.code} {line.account.code} {line.approved_amount}")

        ref = f"PAY-CBMS-{timezone.now().strftime('%H%M%S')}"
        run = PayrollRun.objects.create(
            reference=ref, fiscal_year=fy, period=period, organization=org,
            description="CBMS Budget Payroll Test", status="draft", prepared_by=admin,
        )
        self.stdout.write(f"RUN {run.reference}")

        try:
            psvc.calculate_payroll(run, admin)
            run.refresh_from_db()
            self.stdout.write(self.style.SUCCESS(f"CALC status={run.status} entries={run.entries.count()} gross={run.gross_total} net={run.net_total}"))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"CALC ERR {e}"))

        try:
            psvc.validate_payroll(run, admin)
            run.refresh_from_db()
            self.stdout.write(self.style.SUCCESS(f"VALID status={run.status}"))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"VALID ERR {e}"))

        try:
            psvc.submit_payroll(run, admin)
            run.refresh_from_db()
            self.stdout.write(self.style.SUCCESS(f"SUBMIT status={run.status}"))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"SUBMIT ERR {e}"))

        try:
            psvc.approve_payroll(run, admin)
            run.refresh_from_db()
            self.stdout.write(self.style.SUCCESS(f"APPROVE status={run.status}"))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"APPROVE ERR {e}"))

        self.stdout.write(self.style.SUCCESS("DONE"))
