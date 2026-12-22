"""Module: tests.
"""
from django.test import TestCase
from decimal import Decimal
from accounts.models import User
from workflow.models import ApprovalRequest


class WorkflowTest(TestCase):
    """WorkflowTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("wfuser", "wf@test.gov.gm", "pass")

    def test_approval_request_create(self):
        """Test: approval request create."""
        ar = ApprovalRequest.objects.create(
            module="payables", reference="AR-001", title="Invoice Approval",
            submitted_by=self.user, amount=Decimal("100000.00"),
            status="pending",
        )
        self.assertEqual(ar.status, "pending")
        self.assertIsNotNone(ar.submitted_at)

    def test_approval_request_str(self):
        """Test: approval request str."""
        ar = ApprovalRequest.objects.create(
            module="payables", reference="AR-002", title="Test",
            submitted_by=self.user, status="pending",
        )
        self.assertEqual(str(ar), "AR-002 - Test")
