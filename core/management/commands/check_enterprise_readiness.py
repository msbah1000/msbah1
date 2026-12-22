"""Module: check enterprise readiness.
"""
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection

class Command(BaseCommand):
    """Command."""
    help="Run GIFMIS enterprise-core configuration checks before staging/production."

    def handle(self,*args,**options):
        """handle."""
        failures=[]
        warnings=[]

        from organizations.models import OrganizationUnit
        from ledger.models import FiscalYear,AccountingPeriod,PostingConfiguration
        from system_admin.models import UserSecurityProfile,RoleProfile
        from workflow_engine.models import WorkflowDefinition

        if settings.DEBUG:
            warnings.append("DEBUG is enabled.")
        if not settings.AUTH_PASSWORD_VALIDATORS:
            failures.append("Password validators are disabled.")

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception as exc:
            failures.append(f"Database connectivity failed: {exc}")

        be00=OrganizationUnit.objects.filter(be_code="00",active=True).first()
        if not be00:
            failures.append("BE 00 / Central Payment Centre (Treasury) is not configured.")

        # OrganizationUnit.be_code is unique at database level.

        unassigned=OrganizationUnit.objects.filter(active=True,be_code__isnull=True).count()
        if unassigned:
            warnings.append(f"{unassigned} active organizations have no BE code.")

        fy=FiscalYear.objects.filter(is_current=True,is_closed=False).first()
        if not fy:
            failures.append("No current open fiscal year.")
        elif not AccountingPeriod.objects.filter(fiscal_year=fy,is_open=True).exists():
            failures.append("Current fiscal year has no open accounting period.")

        if not PostingConfiguration.objects.filter(active=True).exists():
            failures.append("No active General Ledger posting configuration.")

        if not RoleProfile.objects.filter(active=True).exists():
            warnings.append("No active GIFMIS RoleProfile records.")

        if not WorkflowDefinition.objects.filter(active=True).exists():
            warnings.append("No active canonical workflow definitions.")

        mfa_required=UserSecurityProfile.objects.filter(mfa_required=True).count()
        mfa_unenrolled=UserSecurityProfile.objects.filter(mfa_required=True,mfa_enrolled=False).count()
        if mfa_unenrolled:
            warnings.append(f"{mfa_unenrolled}/{mfa_required} MFA-required users are not enrolled.")

        self.stdout.write("GIFMIS Enterprise Readiness Check")
        self.stdout.write("="*40)
        for msg in failures:
            self.stdout.write(self.style.ERROR("FAIL: "+msg))
        for msg in warnings:
            self.stdout.write(self.style.WARNING("WARN: "+msg))
        if not failures:
            self.stdout.write(self.style.SUCCESS("Core readiness checks passed."))
        else:
            raise SystemExit(2)
