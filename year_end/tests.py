"""Module: tests.
"""
from datetime import date
from django.test import TestCase
from django.core.exceptions import ValidationError
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear, AccountingPeriod
from .models import YearEndChecklist
from .services import certify_checklist, reopen_period

class YearEndControlTests(TestCase):
    """YearEndControlTests."""
    def setUp(self):
        """setUp."""
        self.org = OrganizationUnit.objects.create(
            code="AGD34", name="AGD Phase 34", unit_type="department",
            be_code="00", is_payment_centre=True
        )
        self.u1 = User.objects.create_user(username="p34", password="Passw0rd!!", organization=self.org)
        self.u2 = User.objects.create_user(username="r34", password="Passw0rd!!", organization=self.org)
        self.u3 = User.objects.create_user(username="a34", password="Passw0rd!!", organization=self.org)
        self.fy = FiscalYear.objects.create(
            name="2034", start_date=date(2034,1,1), end_date=date(2034,12,31),
            is_current=True, is_closed=False
        )
        self.period = AccountingPeriod.objects.create(
            fiscal_year=self.fy, period_no=1, name="January",
            start_date=date(2034,1,1), end_date=date(2034,1,31), is_open=False
        )

    def test_reopen_requires_reason_and_independent_approver(self):
        """Test: reopen requires reason and independent approver."""
        with self.assertRaises(ValidationError):
            reopen_period(self.period, self.u1, self.u1, "")

    def test_certification_requires_complete_checklist(self):
        """Test: certification requires complete checklist."""
        c = YearEndChecklist.objects.create(
            fiscal_year=self.fy, organization=self.org, prepared_by=self.u1
        )
        with self.assertRaises(ValidationError):
            certify_checklist(c, self.u2, self.u3)
