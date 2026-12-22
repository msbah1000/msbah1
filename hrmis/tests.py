"""Module: tests.
"""
from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear
from coa.models import Account, ChartOfAccountsVersion
from payroll.models import Employee
from hrmis.models import (
    Grade, EstablishmentPost, PersonnelProfile, RecruitmentRequest, JobApplication,
    LeaveType, LeaveRequest, LeaveBalance, PersonnelAction, DisciplinaryCase,
    TrainingRecord, Separation, JobTitle, EmployeeDocument, Dependant,
    EmployeeBankDetail, OnboardingChecklist, AttendanceRecord, Timesheet,
    PerformanceCycle, PerformanceAppraisal, PerformanceObjective, TrainingCourse,
    TrainingNomination, Grievance, SuccessionPlan, HRCaseNote,
)


class HrmisTest(TestCase):
    """HrmisTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("hruser", "hr@test.gov.gm", "pass")
        self.org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        self.fy = FiscalYear.objects.create(
            name="2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            is_current=True, is_closed=False,
        )
        self.version = ChartOfAccountsVersion.objects.create(
            code="COA-2026", name="COA 2026", effective_from="2026-01-01", status="active",
        )
        self.expense_acct = Account.objects.create(
            code="6101", name="Goods and Services", account_type="expense",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        from budget.models import BudgetVersion, BudgetLine
        self.budget_ver = BudgetVersion.objects.create(
            name="CBMS 2026", fiscal_year=self.fy, version_type="approved",
            status="approved", created_by=self.user,
        )
        self.line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("2000000.00"),
        )
        from payroll.models import SalaryGrade, EstablishmentPost as PayEstablishmentPost
        pay_grade = SalaryGrade.objects.create(
            code="G10", name="Grade 10", basic_salary=Decimal("30000.00"),
        )
        pay_post = PayEstablishmentPost.objects.create(
            post_code="POST-001", title="Accountant", organization=self.org,
            grade=pay_grade, approved_positions=1, occupied_positions=0,
        )
        self.employee = Employee.objects.create(
            employee_number="EMP-001", national_id="NAT-001", full_name="John Doe",
            date_of_birth=date(1980, 1, 1), organization=self.org, post=pay_post,
            grade=pay_grade, appointment_date=date(2010, 1, 1),
            bank_name="CBG", bank_account_name="John Doe", bank_account_number="ACC-001",
            status="active",
        )
        self.grade = Grade.objects.create(
            code="G10", name="Grade 10", minimum_salary=Decimal("20000.00"),
            maximum_salary=Decimal("40000.00"), active=True,
        )
        self.post = EstablishmentPost.objects.create(
            reference="POST-001", organization=self.org, job_title="Accountant",
            grade=self.grade, approved_positions=5, filled_positions=0,
            budget_line=self.line, status="vacant", effective_date=date(2026, 1, 1),
        )

    def test_grade_create(self):
        """Test: grade create."""
        grade = Grade.objects.create(
            code="G100", name="Grade 100", minimum_salary=Decimal("20000.00"),
            maximum_salary=Decimal("40000.00"), active=True,
        )
        self.assertEqual(grade.code, "G100")

    def test_grade_max_below_min_rejected(self):
        """Test: grade max below min rejected."""
        with self.assertRaises(ValidationError):
            Grade(
                code="G11", name="Grade 11", minimum_salary=Decimal("40000.00"),
                maximum_salary=Decimal("20000.00"), active=True,
            ).full_clean()

    def test_establishment_post_create(self):
        """Test: establishment post create."""
        grade = Grade.objects.create(
            code="G12", name="Grade 12", minimum_salary=Decimal("30000.00"),
            maximum_salary=Decimal("50000.00"), active=True,
        )
        post = EstablishmentPost.objects.create(
            reference="POST-007", organization=self.org, job_title="Accountant",
            grade=grade, approved_positions=5, filled_positions=2,
            budget_line=self.line, status="vacant", effective_date=date(2026, 1, 1),
        )
        self.assertEqual(post.vacancies, 3)

    def test_establishment_post_filled_exceeds_approved_rejected(self):
        """Test: establishment post filled exceeds approved rejected."""
        grade = Grade.objects.create(code="G13", name="Grade 13", active=True)
        with self.assertRaises(ValidationError):
            EstablishmentPost(
                reference="POST-002", organization=self.org, job_title="Bad",
                grade=grade, approved_positions=2, filled_positions=5,
                effective_date=date(2026, 1, 1),
            ).full_clean()

    def test_personnel_profile_create(self):
        """Test: personnel profile create."""
        grade = Grade.objects.create(code="G14", name="Grade 14", active=True)
        post = EstablishmentPost.objects.create(
            reference="POST-003", organization=self.org, job_title="Auditor",
            grade=grade, approved_positions=1, filled_positions=0,
            effective_date=date(2026, 1, 1),
        )
        profile = PersonnelProfile.objects.create(
            employee=self.employee, post=post,
            appointment_date=date(2010, 1, 1), status="active",
        )
        self.assertEqual(profile.employee, self.employee)

    def test_recruitment_request_exceeds_vacancies_rejected(self):
        """Test: recruitment request exceeds vacancies rejected."""
        grade = Grade.objects.create(code="G15", name="Grade 15", active=True)
        post = EstablishmentPost.objects.create(
            reference="POST-004", organization=self.org, job_title="Clerk",
            grade=grade, approved_positions=2, filled_positions=2,
            effective_date=date(2026, 1, 1),
        )
        with self.assertRaises(ValidationError):
            RecruitmentRequest.objects.create(
                reference="RR-2026-0001", post=post, positions_requested=5,
                justification="Need more", requested_by=self.user,
            ).full_clean()

    def test_leave_type_create(self):
        """Test: leave type create."""
        lt = LeaveType.objects.create(
            code="ANNUAL", name="Annual Leave", annual_entitlement_days=21,
            paid=True, active=True,
        )
        self.assertEqual(lt.code, "ANNUAL")

    def test_leave_request_end_before_start_rejected(self):
        """Test: leave request end before start rejected."""
        lt = LeaveType.objects.create(code="SICK", name="Sick Leave", active=True)
        with self.assertRaises(ValidationError):
            LeaveRequest.objects.create(
                reference="LR-2026-0001", employee=self.employee, leave_type=lt,
                start_date=date(2026, 3, 1), end_date=date(2026, 2, 1),
                days_requested=5, requested_by=self.user,
            ).full_clean()

    def test_leave_balance_available(self):
        """Test: leave balance available."""
        lt = LeaveType.objects.create(code="CASUAL", name="Casual Leave", active=True)
        lb = LeaveBalance.objects.create(
            employee=self.employee, leave_type=lt, year=2026,
            entitlement=Decimal("10.00"), used=Decimal("3.00"),
            adjustment=Decimal("1.00"),
        )
        self.assertEqual(lb.available, Decimal("8.00"))

    def test_personnel_action_create(self):
        """Test: personnel action create."""
        grade1 = Grade.objects.create(code="G16", name="Grade 16", active=True)
        grade2 = Grade.objects.create(code="G17", name="Grade 17", active=True)
        action = PersonnelAction.objects.create(
            reference="PA-2026-0001", employee=self.employee, action_type="promotion",
            effective_date=date(2026, 2, 1), from_organization=self.org,
            to_organization=self.org, from_grade=grade1, to_grade=grade2,
            new_basic_salary=Decimal("35000.00"), status="draft",
        )
        self.assertEqual(action.action_type, "promotion")

    def test_disciplinary_case_create(self):
        """Test: disciplinary case create."""
        case = DisciplinaryCase.objects.create(
            reference="DC-2026-0001", employee=self.employee,
            opened_date=date(2026, 2, 1), allegation="Absenteeism",
            status="open", created_by=self.user,
        )
        self.assertTrue(case.confidential)

    def test_training_record_create(self):
        """Test: training record create."""
        tr = TrainingRecord.objects.create(
            reference="TR-2026-0001", employee=self.employee,
            course_title="Excel", provider="ITC",
            start_date=date(2026, 2, 1), end_date=date(2026, 2, 15),
            cost=Decimal("5000.00"), sponsored=True,
        )
        self.assertEqual(tr.cost, Decimal("5000.00"))

    def test_separation_create(self):
        """Test: separation create."""
        sep = Separation.objects.create(
            reference="SEP-2026-0001", employee=self.employee,
            separation_type="retirement", effective_date=date(2026, 12, 31),
            reason="Retirement age reached", terminal_benefit=Decimal("500000.00"),
            approved_by=self.user,
        )
        self.assertEqual(sep.separation_type, "retirement")

    def test_job_title_create(self):
        """Test: job title create."""
        jt = JobTitle.objects.create(
            code="ACCT", title="Accountant", job_family="Finance",
            active=True,
        )
        self.assertEqual(jt.code, "ACCT")

    def test_dependant_percentage_range(self):
        """Test: dependant percentage range."""
        grade = Grade.objects.create(code="G18", name="Grade 18", active=True)
        post = EstablishmentPost.objects.create(
            reference="POST-005", organization=self.org, job_title="Officer",
            grade=grade, approved_positions=1, filled_positions=0,
            effective_date=date(2026, 1, 1),
        )
        profile = PersonnelProfile.objects.create(
            employee=self.employee, post=post,
            appointment_date=date(2010, 1, 1),
        )
        with self.assertRaises(ValidationError):
            Dependant.objects.create(
                employee=profile, name="Spouse", relationship="Spouse",
                beneficiary_percentage=150,
            ).full_clean()

    def test_attendance_record_unique_together(self):
        """Test: attendance record unique together."""
        AttendanceRecord.objects.create(
            employee=self.employee, attendance_date=date(2026, 2, 1),
            status="present",
        )
        with self.assertRaises(Exception):
            AttendanceRecord.objects.create(
                employee=self.employee, attendance_date=date(2026, 2, 1),
                status="absent",
            ).full_clean()

    def test_timesheet_create(self):
        """Test: timesheet create."""
        ts = Timesheet.objects.create(
            employee=self.employee, week_start=date(2026, 2, 2),
            regular_hours=Decimal("40.00"), overtime_hours=Decimal("5.00"),
            status="draft",
        )
        self.assertEqual(ts.regular_hours, Decimal("40.00"))

    def test_performance_cycle_create(self):
        """Test: performance cycle create."""
        pc = PerformanceCycle.objects.create(
            organization=self.org, name="2026 Cycle", year=2026,
            start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            active=True,
        )
        self.assertEqual(str(pc), "2026 Cycle 2026")

    def test_performance_appraisal_calculate_overall(self):
        """Test: performance appraisal calculate overall."""
        pc = PerformanceCycle.objects.create(
            organization=self.org, name="2026 Cycle", year=2026,
            start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
        )
        appraisal = PerformanceAppraisal.objects.create(
            reference="PA-2026-0001", cycle=pc, employee=self.employee,
            manager=self.user, objectives_score=Decimal("80.00"),
            competency_score=Decimal("70.00"), status="draft",
        )
        self.assertEqual(appraisal.calculate_overall(), Decimal("75.00"))

    def test_training_course_create(self):
        """Test: training course create."""
        tc = TrainingCourse.objects.create(
            code="TC-001", title="Python", provider="ITC",
            mandatory=True, active=True,
        )
        self.assertEqual(tc.code, "TC-001")

    def test_training_nomination_create(self):
        """Test: training nomination create."""
        tc = TrainingCourse.objects.create(code="TC-002", title="Java", active=True)
        tn = TrainingNomination.objects.create(
            reference="TN-2026-0001", employee=self.employee, course=tc,
            start_date=date(2026, 3, 1), end_date=date(2026, 3, 15),
            cost=Decimal("3000.00"), status="nominated",
        )
        self.assertEqual(tn.status, "nominated")

    def test_grievance_create(self):
        """Test: grievance create."""
        g = Grievance.objects.create(
            reference="GR-2026-0001", employee=self.employee,
            submitted_date=date(2026, 2, 1), subject="Workload",
            details="Too much work", status="open",
        )
        self.assertEqual(g.status, "open")

    def test_succession_plan_create(self):
        """Test: succession plan create."""
        grade = Grade.objects.create(code="G19", name="Grade 19", active=True)
        post = EstablishmentPost.objects.create(
            reference="POST-006", organization=self.org, job_title="Director",
            grade=grade, approved_positions=1, filled_positions=1,
            effective_date=date(2026, 1, 1),
        )
        sp = SuccessionPlan.objects.create(
            post=post, candidate=self.employee, readiness="ready_now",
            active=True,
        )
        self.assertEqual(sp.readiness, "ready_now")
