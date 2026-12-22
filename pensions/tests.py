"""Module: tests.
"""
from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear, AccountingPeriod
from payroll.models import Employee, SalaryGrade, EstablishmentPost
from hrmis.models import Grade
from pensions.models import (
    PensionScheme, PensionMember, ContributionRecord, RetirementCase,
    GratuityCase, SurvivorBenefit, PensionPayrollRun, PensionPayrollEntry,
    PensionDeduction, PensionPaymentBatch,
)


class PensionsTest(TestCase):
    """PensionsTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("penuser", "pen@test.gov.gm", "pass")
        self.org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        self.fy = FiscalYear.objects.create(
            name="2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            is_current=True, is_closed=False,
        )
        self.period = AccountingPeriod.objects.create(
            fiscal_year=self.fy, period_no=1, name="January",
            start_date=date(2026, 1, 1), end_date=date(2026, 1, 31), is_open=True,
        )
        hrmis_grade = Grade.objects.create(
            code="G20", name="Grade 20", minimum_salary=Decimal("30000.00"),
            maximum_salary=Decimal("50000.00"), active=True,
        )
        pay_grade = SalaryGrade.objects.create(
            code="PG20", name="Pay Grade 20", basic_salary=Decimal("40000.00"),
        )
        post = EstablishmentPost.objects.create(
            post_code="POST-PEN", title="Pension Officer", organization=self.org,
            grade=pay_grade, approved_positions=1, occupied_positions=0,
        )
        self.employee = Employee.objects.create(
            employee_number="EMP-PEN", national_id="NAT-PEN-001", full_name="Jane Smith",
            date_of_birth=date(1975, 1, 1), organization=self.org, post=post,
            grade=pay_grade, appointment_date=date(2005, 1, 1),
            bank_name="CBG", bank_account_name="Jane Smith", bank_account_number="ACC-PEN",
            status="active",
        )

    def test_pension_scheme_create(self):
        """Test: pension scheme create."""
        scheme = PensionScheme.objects.create(
            code="PS-001", name="Civil Service Pension", scheme_type="defined_benefit",
            employee_rate=Decimal("0.0500"), employer_rate=Decimal("0.1500"),
            accrual_rate=Decimal("0.0200"), minimum_service_years=Decimal("10.00"),
            retirement_age=60, active=True,
        )
        self.assertEqual(scheme.code, "PS-001")

    def test_pension_member_create(self):
        """Test: pension member create."""
        scheme = PensionScheme.objects.create(
            code="PS-002", name="DC Pension", scheme_type="defined_contribution",
            employee_rate=Decimal("0.0500"), employer_rate=Decimal("0.1000"),
            active=True,
        )
        member = PensionMember.objects.create(
            employee=self.employee, scheme=scheme,
            membership_number="MEM-001", join_date=date(2005, 1, 1),
            pensionable_salary=Decimal("40000.00"),
            employee_contributions=Decimal("20000.00"),
            employer_contributions=Decimal("40000.00"),
        )
        self.assertEqual(member.total_contributions, Decimal("60000.00"))

    def test_pension_member_number_unique(self):
        """Test: pension member number unique."""
        scheme = PensionScheme.objects.create(code="PS-003", name="P3", active=True)
        PensionMember.objects.create(
            employee=self.employee, scheme=scheme, membership_number="MEM-001",
            join_date=date(2005, 1, 1),
        )
        employee2 = Employee.objects.create(
            employee_number="EMP-PEN2", national_id="NAT-PEN-002",
            full_name="Bob Jones", date_of_birth=date(1980, 1, 1),
            organization=self.org, post=self.employee.post,
            grade=self.employee.grade, appointment_date=date(2010, 1, 1),
            bank_name="CBG", bank_account_name="Bob Jones",
            bank_account_number="ACC-PEN2", status="active",
        )
        with self.assertRaises(Exception):
            PensionMember.objects.create(
                employee=employee2, scheme=scheme, membership_number="MEM-001",
                join_date=date(2010, 1, 1),
            ).full_clean()

    def test_contribution_record_create(self):
        """Test: contribution record create."""
        scheme = PensionScheme.objects.create(code="PS-004", name="P4", active=True)
        member = PensionMember.objects.create(
            employee=self.employee, scheme=scheme, membership_number="MEM-002",
            join_date=date(2005, 1, 1), pensionable_salary=Decimal("40000.00"),
        )
        cr = ContributionRecord.objects.create(
            member=member, contribution_date=date(2026, 1, 31),
            pensionable_earnings=Decimal("40000.00"),
            employee_amount=Decimal("2000.00"), employer_amount=Decimal("4000.00"),
        )
        self.assertEqual(cr.pensionable_earnings, Decimal("40000.00"))

    def test_retirement_case_negative_years_rejected(self):
        """Test: retirement case negative years rejected."""
        scheme = PensionScheme.objects.create(code="PS-005", name="P5", active=True)
        member = PensionMember.objects.create(
            employee=self.employee, scheme=scheme, membership_number="MEM-003",
            join_date=date(2005, 1, 1),
        )
        with self.assertRaises(ValidationError):
            RetirementCase.objects.create(
                reference="RC-2026-0001", member=member,
                retirement_date=date(2026, 12, 31), years_of_service=Decimal("-5.00"),
                final_pensionable_salary=Decimal("40000.00"),
                prepared_by=self.user,
            ).full_clean()

    def test_gratuity_case_create(self):
        """Test: gratuity case create."""
        gc = GratuityCase.objects.create(
            reference="GC-2026-0001", employee=self.employee,
            service_years=Decimal("20.00"), qualifying_salary=Decimal("40000.00"),
            gratuity_rate=Decimal("0.1500"), amount=Decimal("120000.00"),
            status="draft", prepared_by=self.user,
        )
        self.assertEqual(gc.amount, Decimal("120000.00"))

    def test_survivor_benefit_percentage_range(self):
        """Test: survivor benefit percentage range."""
        scheme = PensionScheme.objects.create(code="PS-006", name="P6", active=True)
        member = PensionMember.objects.create(
            employee=self.employee, scheme=scheme, membership_number="MEM-004",
            join_date=date(2005, 1, 1),
        )
        with self.assertRaises(ValidationError):
            SurvivorBenefit.objects.create(
                reference="SB-2026-0001", member=member, beneficiary_name="Spouse",
                relationship="Spouse", percentage_share=Decimal("150.00"),
                monthly_amount=Decimal("1000.00"),
            ).full_clean()

    def test_pension_payroll_run_create(self):
        """Test: pension payroll run create."""
        pr = PensionPayrollRun.objects.create(
            reference="PPR-2026-0001", fiscal_year=self.fy, period=self.period,
            gross_pension=Decimal("1000000.00"), deductions=Decimal("50000.00"),
            net_pension=Decimal("950000.00"), status="draft", prepared_by=self.user,
        )
        self.assertEqual(pr.net_pension, Decimal("950000.00"))

    def test_pension_payroll_entry_create(self):
        """Test: pension payroll entry create."""
        scheme = PensionScheme.objects.create(code="PS-007", name="P7", active=True)
        member = PensionMember.objects.create(
            employee=self.employee, scheme=scheme, membership_number="MEM-005",
            join_date=date(2005, 1, 1),
        )
        pr = PensionPayrollRun.objects.create(
            reference="PPR-2026-0002", fiscal_year=self.fy, period=self.period,
            gross_pension=Decimal("1000000.00"), net_pension=Decimal("1000000.00"),
            status="draft", prepared_by=self.user,
        )
        entry = PensionPayrollEntry.objects.create(
            payroll_run=pr, member=member, gross_amount=Decimal("2000.00"),
            deduction_amount=Decimal("100.00"), net_amount=Decimal("1900.00"),
            bank_account_number="ACC-001",
        )
        self.assertEqual(entry.net_amount, Decimal("1900.00"))

    def test_pension_deduction_create(self):
        """Test: pension deduction create."""
        scheme = PensionScheme.objects.create(code="PS-008", name="P8", active=True)
        member = PensionMember.objects.create(
            employee=self.employee, scheme=scheme, membership_number="MEM-006",
            join_date=date(2005, 1, 1),
        )
        pd = PensionDeduction.objects.create(
            member=member, deduction_type="loan", description="Car loan",
            amount=Decimal("500.00"), active=True,
        )
        self.assertEqual(pd.deduction_type, "loan")

    def test_pension_payment_batch_create(self):
        """Test: pension payment batch create."""
        from treasury.models import GovernmentBankAccount
        from coa.models import Account, ChartOfAccountsVersion
        version = ChartOfAccountsVersion.objects.create(
            code="COA-PEN", name="COA Pension", effective_from="2026-01-01", status="active",
        )
        bank_acct = Account.objects.create(
            code="1101", name="TSB Main", account_type="asset",
            posting_allowed=True, active=True, coa_version=version,
        )
        tsa = GovernmentBankAccount.objects.create(
            account_code="TSA-PEN", bank_name="Central Bank", account_name="TSB Pension",
            account_number="PEN-123", currency="GMD", account_type="tsa",
            organization=self.org, current_balance=Decimal("5000000.00"),
            gl_account=bank_acct, is_primary_treasury_account=True,
            is_tsa_member=True, status="active",
        )
        pr = PensionPayrollRun.objects.create(
            reference="PPR-2026-0003", fiscal_year=self.fy, period=self.period,
            gross_pension=Decimal("1000000.00"), net_pension=Decimal("1000000.00"),
            status="draft", prepared_by=self.user,
        )
        batch = PensionPaymentBatch.objects.create(
            reference="PPB-2026-0001", payroll_run=pr, bank_account=tsa,
            total_amount=Decimal("1000000.00"), status="draft", created_by=self.user,
        )
        self.assertEqual(batch.total_amount, Decimal("1000000.00"))
