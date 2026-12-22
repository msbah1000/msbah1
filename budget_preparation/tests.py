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
from budget.models import BudgetVersion, BudgetLine, Programme
from budget_preparation.models import (
    BudgetCycle, BudgetCallCircular, MTEFCeiling, BudgetSubmission,
    BudgetSubmissionLine, BudgetNegotiation, CabinetCeiling, AppropriationAct,
    AppropriationLine, SupplementaryBudget, BudgetVirement, ApprovedEstimateBook,
)


class BudgetPreparationTest(TestCase):
    """BudgetPreparationTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("bpuser", "bp@test.gov.gm", "pass")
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
            name="CBMS 2026 Approved", fiscal_year=self.fy, version_type="approved",
            status="approved", created_by=self.user,
        )
        self.line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("2000000.00"),
        )
        self.programme = Programme.objects.create(
            code="PROG-001", name="General Administration", organization=self.org,
        )

    def test_budget_cycle_create(self):
        """Test: budget cycle create."""
        cycle = BudgetCycle.objects.create(
            fiscal_year=self.fy, title="2026 Budget Cycle",
            submission_deadline=date(2026, 4, 1), status="draft",
            created_by=self.user,
        )
        self.assertEqual(cycle.status, "draft")

    def test_budget_call_circular_create(self):
        """Test: budget call circular create."""
        cycle = BudgetCycle.objects.create(
            fiscal_year=self.fy, title="2026 Budget Cycle", status="call_issued",
            created_by=self.user,
        )
        circular = BudgetCallCircular.objects.create(
            reference="BCC-2026-0001", cycle=cycle, issue_date=date(2026, 1, 15),
            subject="Budget Call", policy_priorities="Health and education",
            submission_guidance="Submit by April", issued_by=self.user,
        )
        self.assertEqual(circular.reference, "BCC-2026-0001")

    def test_mtef_ceiling_total_must_equal_recurrent_plus_development(self):
        """Test: mtef ceiling total must equal recurrent plus development."""
        cycle = BudgetCycle.objects.create(
            fiscal_year=self.fy, title="2026 Budget Cycle", status="draft",
            created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            MTEFCeiling.objects.create(
                cycle=cycle, organization=self.org, year_number=1,
                recurrent_ceiling=Decimal("1000000.00"),
                development_ceiling=Decimal("500000.00"),
                total_ceiling=Decimal("2000000.00"),
            ).full_clean()

    def test_budget_submission_total_must_equal_recurrent_plus_development(self):
        """Test: budget submission total must equal recurrent plus development."""
        cycle = BudgetCycle.objects.create(
            fiscal_year=self.fy, title="2026 Budget Cycle", status="submissions",
            created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            BudgetSubmission.objects.create(
                reference="BS-2026-0001", cycle=cycle, organization=self.org,
                submitted_by=self.user, recurrent_request=Decimal("1000000.00"),
                development_request=Decimal("500000.00"),
                total_request=Decimal("2000000.00"), status="draft",
            ).full_clean()

    def test_budget_submission_line_year1_amount(self):
        """Test: budget submission line year1 amount."""
        cycle = BudgetCycle.objects.create(
            fiscal_year=self.fy, title="2026 Budget Cycle", status="submissions",
            created_by=self.user,
        )
        submission = BudgetSubmission.objects.create(
            reference="BS-2026-0002", cycle=cycle, organization=self.org,
            submitted_by=self.user, recurrent_request=Decimal("1000000.00"),
            development_request=Decimal("500000.00"), total_request=Decimal("1500000.00"),
            status="draft",
        )
        line = BudgetSubmissionLine.objects.create(
            submission=submission, programme=self.programme, account=self.expense_acct,
            recurrent_amount=Decimal("600000.00"), development_amount=Decimal("400000.00"),
        )
        self.assertEqual(line.year1_amount, Decimal("1000000.00"))

    def test_budget_negotiation_recommended_must_equal_recurrent_plus_development(self):
        """Test: budget negotiation recommended must equal recurrent plus development."""
        cycle = BudgetCycle.objects.create(
            fiscal_year=self.fy, title="2026 Budget Cycle", status="negotiation",
            created_by=self.user,
        )
        submission = BudgetSubmission.objects.create(
            reference="BS-2026-0003", cycle=cycle, organization=self.org,
            submitted_by=self.user, recurrent_request=Decimal("1000000.00"),
            development_request=Decimal("500000.00"), total_request=Decimal("1500000.00"),
            status="submitted",
        )
        with self.assertRaises(ValidationError):
            BudgetNegotiation.objects.create(
                reference="BN-2026-0001", submission=submission,
                meeting_date=date(2026, 3, 1), requested_amount=Decimal("1500000.00"),
                recommended_amount=Decimal("1000000.00"),
                recurrent_recommended=Decimal("600000.00"),
                development_recommended=Decimal("300000.00"),
                recorded_by=self.user,
            ).full_clean()

    def test_cabinet_ceiling_total_must_equal_recurrent_plus_development(self):
        """Test: cabinet ceiling total must equal recurrent plus development."""
        cycle = BudgetCycle.objects.create(
            fiscal_year=self.fy, title="2026 Budget Cycle", status="cabinet",
            created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            CabinetCeiling.objects.create(
                cycle=cycle, organization=self.org,
                recurrent_amount=Decimal("1000000.00"),
                development_amount=Decimal("500000.00"),
                total_amount=Decimal("2000000.00"),
                cabinet_date=date(2026, 4, 1), approved_by=self.user,
            ).full_clean()

    def test_appropriation_act_create(self):
        """Test: appropriation act create."""
        cycle = BudgetCycle.objects.create(
            fiscal_year=self.fy, title="2026 Budget Cycle", status="parliament",
            created_by=self.user,
        )
        act = AppropriationAct.objects.create(
            reference="AA-2026-0001", cycle=cycle, bill_number="BILL-001",
            total_appropriation=Decimal("10000000.00"), status="passed",
            created_by=self.user,
        )
        self.assertEqual(act.reference, "AA-2026-0001")

    def test_appropriation_line_total_must_match(self):
        """Test: appropriation line total must match."""
        cycle = BudgetCycle.objects.create(
            fiscal_year=self.fy, title="2026 Budget Cycle", status="appropriated",
            created_by=self.user,
        )
        act = AppropriationAct.objects.create(
            reference="AA-2026-0002", cycle=cycle, total_appropriation=Decimal("10000000.00"),
            status="passed", created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            AppropriationLine.objects.create(
                act=act, organization=self.org,
                recurrent_amount=Decimal("1000000.00"),
                development_amount=Decimal("500000.00"),
                total_amount=Decimal("2000000.00"),
            ).full_clean()

    def test_supplementary_budget_create(self):
        """Test: supplementary budget create."""
        cycle = BudgetCycle.objects.create(
            fiscal_year=self.fy, title="2026 Budget Cycle", status="draft",
            created_by=self.user,
        )
        sup = SupplementaryBudget.objects.create(
            reference="SB-2026-0001", cycle=cycle, organization=self.org,
            reason="Emergency", amount=Decimal("500000.00"),
            requested_by=self.user,
        )
        self.assertEqual(sup.amount, Decimal("500000.00"))

    def test_budget_virement_amount_must_be_positive(self):
        """Test: budget virement amount must be positive."""
        cycle = BudgetCycle.objects.create(
            fiscal_year=self.fy, title="2026 Budget Cycle", status="draft",
            created_by=self.user,
        )
        from_line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("2000000.00"),
        )
        to_line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("1000000.00"),
        )
        with self.assertRaises(ValidationError):
            BudgetVirement.objects.create(
                reference="VI-2026-0001", cycle=cycle, organization=self.org,
                from_budget_line=from_line, to_budget_line=to_line,
                amount=Decimal("0.00"), reason="Test",
                requested_by=self.user,
            ).full_clean()

    def test_budget_virement_same_line_rejected(self):
        """Test: budget virement same line rejected."""
        cycle = BudgetCycle.objects.create(
            fiscal_year=self.fy, title="2026 Budget Cycle", status="draft",
            created_by=self.user,
        )
        line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("2000000.00"),
        )
        with self.assertRaises(ValidationError):
            BudgetVirement.objects.create(
                reference="VI-2026-0002", cycle=cycle, organization=self.org,
                from_budget_line=line, to_budget_line=line,
                amount=Decimal("1000.00"), reason="Test",
                requested_by=self.user,
            ).full_clean()

    def test_approved_estimate_book_create(self):
        """Test: approved estimate book create."""
        cycle = BudgetCycle.objects.create(
            fiscal_year=self.fy, title="2026 Budget Cycle", status="appropriated",
            created_by=self.user,
        )
        book = ApprovedEstimateBook.objects.create(
            reference="EB-2026-0001", cycle=cycle, title="Approved Estimates",
            publication_date=date(2026, 6, 1), total_recurrent=Decimal("8000000.00"),
            total_development=Decimal("2000000.00"), total_budget=Decimal("10000000.00"),
            published_by=self.user,
        )
        self.assertEqual(book.total_budget, Decimal("10000000.00"))
