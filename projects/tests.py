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
from budget.models import BudgetVersion, BudgetLine
from projects.models import (
    Donor, Project, FundingAgreement, ProjectDisbursement,
    ProjectMilestone, ProjectExpenditure, ProjectProgressReport,
)


class ProjectsTest(TestCase):
    """ProjectsTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("projuser", "proj@test.gov.gm", "pass")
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
        self.budget_ver = BudgetVersion.objects.create(
            name="CBMS 2026", fiscal_year=self.fy, version_type="approved",
            status="approved", created_by=self.user,
        )
        self.line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("2000000.00"),
        )
        self.donor = Donor.objects.create(
            code="DONOR-001", name="World Bank", donor_type="multilateral",
            contact_name="Contact", email="wb@test.gov.gm", active=True,
        )

    def test_donor_create(self):
        """Test: donor create."""
        self.assertEqual(self.donor.code, "DONOR-001")

    def test_donor_code_unique(self):
        """Test: donor code unique."""
        with self.assertRaises(Exception):
            Donor.objects.create(code="DONOR-001", name="Dup", active=True)

    def test_project_create(self):
        """Test: project create."""
        project = Project.objects.create(
            project_code="PRJ-001", name="Road Project", organization=self.org,
            start_date=date(2026, 1, 1), end_date=date(2027, 12, 31),
            approved_budget=Decimal("10000000.00"), counterpart_funding=Decimal("2000000.00"),
            project_manager="PM Name", status="planned", created_by=self.user,
        )
        self.assertEqual(project.project_code, "PRJ-001")
        self.assertEqual(project.available_funds, Decimal("2000000.00"))

    def test_project_end_before_start_rejected(self):
        """Test: project end before start rejected."""
        with self.assertRaises(ValidationError):
            Project(
                project_code="PRJ-002", name="Bad Project", organization=self.org,
                start_date=date(2027, 1, 1), end_date=date(2026, 1, 1),
                created_by=self.user,
            ).full_clean()

    def test_project_code_unique(self):
        """Test: project code unique."""
        Project.objects.create(
            project_code="PRJ-001", name="Original", organization=self.org,
            start_date=date(2026, 1, 1), end_date=date(2027, 1, 1),
            created_by=self.user,
        )
        with self.assertRaises(Exception):
            Project.objects.create(
                project_code="PRJ-001", name="Dup", organization=self.org,
                start_date=date(2026, 1, 1), end_date=date(2027, 1, 1),
                created_by=self.user,
            ).full_clean()

    def test_funding_agreement_grant_plus_loan_equals_committed(self):
        """Test: funding agreement grant plus loan equals committed."""
        project = Project.objects.create(
            project_code="PRJ-003", name="FA Project", organization=self.org,
            start_date=date(2026, 1, 1), end_date=date(2027, 1, 1),
            created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            FundingAgreement.objects.create(
                reference="FA-2026-0001", project=project, donor=self.donor,
                committed_amount=Decimal("1000000.00"), grant_amount=Decimal("600000.00"),
                loan_amount=Decimal("300000.00"), status="draft",
            ).full_clean()

    def test_project_disbursement_amount_positive(self):
        """Test: project disbursement amount positive."""
        project = Project.objects.create(
            project_code="PRJ-004", name="Disb Project", organization=self.org,
            start_date=date(2026, 1, 1), end_date=date(2027, 1, 1),
            approved_budget=Decimal("1000000.00"), created_by=self.user,
        )
        fa = FundingAgreement.objects.create(
            reference="FA-2026-0002", project=project, donor=self.donor,
            committed_amount=Decimal("1000000.00"), grant_amount=Decimal("1000000.00"),
            status="active",
        )
        from treasury.models import GovernmentBankAccount
        tsa = GovernmentBankAccount.objects.create(
            account_code="TSA-PROJ", bank_name="Central Bank", account_name="Project",
            account_number="PROJ-123", currency="GMD", account_type="project",
            organization=self.org, current_balance=Decimal("2000000.00"),
            status="active",
        )
        with self.assertRaises(ValidationError):
            ProjectDisbursement.objects.create(
                reference="PD-2026-0001", project=project, funding_agreement=fa,
                bank_account=tsa, amount=Decimal("0.00"), status="expected",
                recorded_by=self.user,
            ).full_clean()

    def test_project_milestone_weight_range(self):
        """Test: project milestone weight range."""
        project = Project.objects.create(
            project_code="PRJ-005", name="Milestone Project", organization=self.org,
            start_date=date(2026, 1, 1), end_date=date(2027, 1, 1),
            created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            ProjectMilestone.objects.create(
                project=project, title="Design", target_date=date(2026, 6, 1),
                weight_percent=Decimal("150.00"), status="not_started",
            ).full_clean()

    def test_project_expenditure_exceeds_available_funds_rejected(self):
        """Test: project expenditure exceeds available funds rejected."""
        project = Project.objects.create(
            project_code="PRJ-006", name="Expend Project", organization=self.org,
            start_date=date(2026, 1, 1), end_date=date(2027, 1, 1),
            approved_budget=Decimal("1000000.00"), counterpart_funding=Decimal("0.00"),
            created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            ProjectExpenditure.objects.create(
                reference="PE-2026-0001", project=project,
                expenditure_date=date(2026, 2, 1), amount=Decimal("2000000.00"),
                description="Over budget", recorded_by=self.user,
            ).full_clean()

    def test_project_progress_report_range(self):
        """Test: project progress report range."""
        project = Project.objects.create(
            project_code="PRJ-007", name="Progress Project", organization=self.org,
            start_date=date(2026, 1, 1), end_date=date(2027, 1, 1),
            created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            ProjectProgressReport.objects.create(
                project=project, report_date=date(2026, 3, 1),
                financial_progress_percent=Decimal("101.00"),
                prepared_by=self.user,
            ).full_clean()
