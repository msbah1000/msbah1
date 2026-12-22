"""Module: tests.
"""
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth.models import Group
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear, AccountingPeriod
from payroll.models import Employee, PayrollRun, SalaryGrade, EstablishmentPost
from payroll import services as psvc
from coa.models import Account, AccountingDimension
from datetime import date


class PayrollTest(TestCase):
    """PayrollTest."""
    def setUp(self):
        """setUp."""
        self.org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        self.fy = FiscalYear.objects.create(
            name="2026", start_date="2026-01-01", end_date="2026-12-31", is_current=True
        )
        self.period = AccountingPeriod.objects.create(
            fiscal_year=self.fy, period_no=1, name="January 2026",
            start_date="2026-01-01", end_date="2026-01-31", is_open=True,
        )
        self.admin = User.objects.create_superuser("admin", "admin@test.gov.gm", "pass")
        self.preparer = User.objects.create_user("prep", "prep@test.gov.gm", "pass")
        self.preparer.organization = self.org
        self.preparer.save()
        self.approver = User.objects.create_user("appr", "appr@test.gov.gm", "pass")
        self.approver.organization = self.org
        self.approver.save()

        self.grade_account = Account.objects.create(
            code="6100", name="Salaries", account_type="expense",
            posting_allowed=True, active=True,
        )
        self.grade = SalaryGrade.objects.create(
            code="G1", name="Grade 1", basic_salary=Decimal("1000.00"), active=True,
        )
        self.post = EstablishmentPost.objects.create(
            post_code="POST-001", title="Officer", organization=self.org,
            grade=self.grade, approved_positions=1, occupied_positions=0, status="approved",
        )
        self.emp = Employee.objects.create(
            employee_number="EMP-0001", national_id="NID-0001", full_name="John Doe",
            date_of_birth=date(1980, 1, 1), organization=self.org, post=self.post,
            grade=self.grade, appointment_date=date(2020, 1, 1),
            bank_name="Bank", bank_account_name="John Doe", bank_account_number="1234567890",
            status="active",
        )

    def test_validate_blocks_submit_on_critical_issue(self):
        """Test: validate blocks submit on critical issue."""
        run = PayrollRun.objects.create(
            reference="PAY-TEST-001", fiscal_year=self.fy, period=self.period,
            organization=self.org, description="Test", status="draft", prepared_by=self.preparer,
        )
        psvc.calculate_payroll(run, self.preparer)
        run.refresh_from_db()
        self.assertEqual(run.status, "calculated")

        # Make an entry fail validation (negative net pay via a deduction > gross)
        entry = run.entries.first()
        entry.deductions_total = Decimal("2000.00")
        entry.net_pay = entry.gross_pay - entry.deductions_total
        entry.save(update_fields=["deductions_total", "net_pay"])

        critical = psvc.validate_payroll(run, self.admin)
        self.assertGreater(critical, 0)
        run.refresh_from_db()
        self.assertEqual(run.status, "calculated")

        with self.assertRaises(ValueError):
            psvc.submit_payroll(run, self.preparer)

    def test_approve_enforces_segregation_of_duties(self):
        """Test: approve enforces segregation of duties."""
        run = PayrollRun.objects.create(
            reference="PAY-TEST-002", fiscal_year=self.fy, period=self.period,
            organization=self.org, description="Test", status="submitted",
            prepared_by=self.preparer, net_total=Decimal("1000.00"),
        )
        # Preparer cannot approve
        with self.assertRaises(ValueError):
            psvc.approve_payroll(run, self.preparer)
        # Approver can approve
        psvc.approve_payroll(run, self.approver)
        run.refresh_from_db()
        self.assertEqual(run.status, "approved")
