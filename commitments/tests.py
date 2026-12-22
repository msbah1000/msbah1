"""Module: tests.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from threading import Barrier
from unittest import skipUnless

from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection
from django.test import TestCase, TransactionTestCase
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear
from coa.models import Account, ChartOfAccountsVersion
from budget.models import BudgetVersion, BudgetLine
from commitments.models import Commitment, CommitmentAmendment, BudgetControlLog
from commitments.services import check_budget, submit_commitment, approve_commitment, liquidate_commitment


class CommitmentTest(TestCase):
    """CommitmentTest."""
    def setUp(self):
        """setUp."""
        self.preparer = User.objects.create_user("prep", "prep@test.gov.gm", "pass")
        self.approver = User.objects.create_user("appr", "appr@test.gov.gm", "pass")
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
            status="approved", created_by=self.preparer,
        )
        self.line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("1000000.00"),
        )

    def test_check_budget_pass(self):
        """Test: check budget pass."""
        passed, available = check_budget(
            budget_line=self.line, amount=Decimal("500000.00"), organization=self.org,
            user=self.preparer,
        )
        self.assertTrue(passed)
        self.assertEqual(available, Decimal("1000000.00"))

    def test_check_budget_fail(self):
        """Test: check budget fail."""
        passed, available = check_budget(
            budget_line=self.line, amount=Decimal("2000000.00"), organization=self.org,
            user=self.preparer,
        )
        self.assertFalse(passed)

    def test_budget_control_log_created_on_check(self):
        """Test: budget control log created on check."""
        check_budget(
            budget_line=self.line, amount=Decimal("500000.00"), organization=self.org,
            user=self.preparer, transaction_reference="TEST-001",
        )
        self.assertEqual(BudgetControlLog.objects.count(), 1)
        log = BudgetControlLog.objects.first()
        self.assertEqual(log.result, "passed")

    def test_commitment_create_and_clean(self):
        """Test: commitment create and clean."""
        c = Commitment.objects.create(
            reference="COM-2026-000001", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, commitment_type="purchase", description="Test commitment",
            beneficiary="Test Supplier", amount=Decimal("500000.00"),
            status="draft", created_by=self.preparer,
        )
        self.assertEqual(c.outstanding_amount, Decimal("500000.00"))
        self.assertEqual(c.status, "draft")

    def test_commitment_amount_zero_rejected(self):
        """Test: commitment amount zero rejected."""
        with self.assertRaises(ValidationError):
            c = Commitment(
                reference="COM-2026-000002", organization=self.org, fiscal_year=self.fy,
                budget_line=self.line, commitment_type="purchase", description="Test",
                beneficiary="Supplier", amount=Decimal("0"),
                status="draft", created_by=self.preparer,
            )
            c.full_clean()

    def test_commitment_budget_line_wrong_org_rejected(self):
        """Test: commitment budget line wrong org rejected."""
        other_org = OrganizationUnit.objects.create(
            code="BE06", name="Ministry Six", unit_type="ministry", be_code="06",
        )
        other_line = BudgetLine.objects.create(
            version=self.budget_ver, organization=other_org, account=self.expense_acct,
            approved_amount=Decimal("1000000.00"),
        )
        with self.assertRaises(ValidationError):
            c = Commitment(
                reference="COM-2026-000003", organization=self.org, fiscal_year=self.fy,
                budget_line=other_line, commitment_type="purchase", description="Test",
                beneficiary="Supplier", amount=Decimal("100000.00"),
                status="draft", created_by=self.preparer,
            )
            c.full_clean()

    def test_submit_and_approve_commitment(self):
        """Test: submit and approve commitment."""
        c = Commitment.objects.create(
            reference="COM-2026-000004", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, commitment_type="purchase", description="Test",
            beneficiary="Supplier", amount=Decimal("100000.00"),
            status="draft", created_by=self.preparer,
        )
        submit_commitment(c, self.preparer)
        c.refresh_from_db()
        self.assertEqual(c.status, "submitted")

        approve_commitment(c, self.approver)
        c.refresh_from_db()
        self.assertEqual(c.status, "approved")
        self.assertEqual(c.approved_by, self.approver)

    def test_approve_commitment_budget_fail(self):
        """Test: approve commitment budget fail."""
        c = Commitment.objects.create(
            reference="COM-2026-000005", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, commitment_type="purchase", description="Test",
            beneficiary="Supplier", amount=Decimal("2000000.00"),
            status="submitted", created_by=self.preparer,
        )
        with self.assertRaises(ValueError):
            approve_commitment(c, self.approver)

    def test_liquidate_commitment(self):
        """Test: liquidate commitment."""
        c = Commitment.objects.create(
            reference="COM-2026-000006", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, commitment_type="purchase", description="Test",
            beneficiary="Supplier", amount=Decimal("100000.00"),
            status="approved", created_by=self.preparer, approved_by=self.approver,
        )
        liq = liquidate_commitment(c, Decimal("40000.00"), self.preparer, source_module="payables")
        c.refresh_from_db()
        self.assertEqual(c.liquidated_amount, Decimal("40000.00"))
        self.assertEqual(c.status, "partially_liquidated")
        self.assertEqual(liq.reference.startswith("LIQ-2026-"), True)

    def test_liquidate_full_commitment(self):
        """Test: liquidate full commitment."""
        c = Commitment.objects.create(
            reference="COM-2026-000007", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, commitment_type="purchase", description="Test",
            beneficiary="Supplier", amount=Decimal("100000.00"),
            status="approved", created_by=self.preparer, approved_by=self.approver,
        )
        liquidate_commitment(c, Decimal("100000.00"), self.preparer, source_module="payables")
        c.refresh_from_db()
        self.assertEqual(c.status, "liquidated")
        self.assertEqual(c.outstanding_amount, Decimal("0.00"))

    def test_liquidate_exceeds_outstanding_rejected(self):
        """Test: liquidate exceeds outstanding rejected."""
        c = Commitment.objects.create(
            reference="COM-2026-000008", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, commitment_type="purchase", description="Test",
            beneficiary="Supplier", amount=Decimal("100000.00"),
            status="approved", created_by=self.preparer, approved_by=self.approver,
        )
        with self.assertRaises(ValueError):
            liquidate_commitment(c, Decimal("200000.00"), self.preparer)

    def test_commitment_amendment_create(self):
        """Test: commitment amendment create."""
        c = Commitment.objects.create(
            reference="COM-2026-000009", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, commitment_type="purchase", description="Test",
            beneficiary="Supplier", amount=Decimal("100000.00"),
            status="approved", created_by=self.preparer, approved_by=self.approver,
        )
        amend = CommitmentAmendment.objects.create(
            reference="COM-AMD-2026-0001", commitment=c,
            previous_amount=Decimal("100000.00"), revised_amount=Decimal("150000.00"),
            reason="Scope increase", status="draft", requested_by=self.preparer,
        )
        self.assertEqual(amend.previous_amount, Decimal("100000.00"))
        self.assertEqual(amend.revised_amount, Decimal("150000.00"))

    def test_commitment_amendment_negative_rejected(self):
        """Test: commitment amendment negative rejected."""
        c = Commitment.objects.create(
            reference="COM-2026-000010", organization=self.org, fiscal_year=self.fy,
            budget_line=self.line, commitment_type="purchase", description="Test",
            beneficiary="Supplier", amount=Decimal("100000.00"),
            status="approved", created_by=self.preparer, approved_by=self.approver,
        )
        with self.assertRaises(ValidationError):
            amend = CommitmentAmendment(
                reference="COM-AMD-2026-0002", commitment=c,
                previous_amount=Decimal("100000.00"), revised_amount=Decimal("-50000.00"),
                reason="Bad", status="draft", requested_by=self.preparer,
            )
            amend.full_clean()


@skipUnless(connection.vendor == "postgresql", "Requires PostgreSQL row locking")
class CommitmentApprovalConcurrencyTest(TransactionTestCase):
    """Ensure simultaneous approvals cannot over-reserve a budget line."""

    reset_sequences = True

    def setUp(self):
        self.org = OrganizationUnit.objects.create(
            code="BE77", name="Concurrency Test MDA", unit_type="ministry", be_code="77",
        )
        self.preparer = User.objects.create_user("race-preparer", password="test-pass-123")
        self.approver = User.objects.create_user("race-approver", password="test-pass-123")
        self.fy = FiscalYear.objects.create(
            name="2098", start_date=date(2098, 1, 1), end_date=date(2098, 12, 31),
            is_current=True, is_closed=False,
        )
        coa = ChartOfAccountsVersion.objects.create(
            code="RACE-COA", name="Concurrency chart", effective_from="2098-01-01", status="active",
        )
        account = Account.objects.create(
            code="RACE-6101", name="Concurrency test expense", account_type="expense",
            posting_allowed=True, active=True, coa_version=coa,
        )
        version = BudgetVersion.objects.create(
            name="Concurrency budget", fiscal_year=self.fy, version_type="approved",
            status="approved", created_by=self.preparer,
        )
        self.line = BudgetLine.objects.create(
            version=version, organization=self.org, account=account,
            approved_amount=Decimal("100.00"),
        )
        self.commitments = [
            Commitment.objects.create(
                reference=f"RACE-COM-{index}", organization=self.org, fiscal_year=self.fy,
                budget_line=self.line, commitment_type="purchase",
                description=f"Concurrent commitment {index}", amount=Decimal("75.00"),
                status="submitted", created_by=self.preparer,
            )
            for index in (1, 2)
        ]

    def test_only_one_concurrent_commitment_can_reserve_available_budget(self):
        barrier = Barrier(2)

        def approve(reference):
            close_old_connections()
            try:
                commitment = Commitment.objects.get(reference=reference)
                barrier.wait(timeout=15)
                try:
                    approve_commitment(commitment, self.approver)
                    return "approved"
                except ValueError:
                    return "rejected"
            finally:
                close_old_connections()

        references = [item.reference for item in self.commitments]
        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(executor.map(approve, references))

        self.assertCountEqual(outcomes, ["approved", "rejected"])
        self.assertEqual(
            Commitment.objects.filter(
                budget_line=self.line, status__in=["approved", "partially_liquidated"]
            ).count(),
            1,
        )
