"""Module: tests.
"""
from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import User
from organizations.models import OrganizationUnit
from internal_controls.models import SegregationOfDutiesRule
from internal_controls.services import enforce_sod


class InternalControlTests(TestCase):
    """InternalControlTests."""
    def setUp(self):
        """setUp."""
        self.org = OrganizationUnit.objects.create(
            code="IC35",
            name="Internal Controls Test",
            unit_type="department",
            be_code="35",
        )
        self.u1 = User.objects.create_user(
            username="ic1", password="Passw0rd!!", organization=self.org
        )
        self.u2 = User.objects.create_user(
            username="ic2", password="Passw0rd!!", organization=self.org
        )

    def test_sod_rejects_same_user(self):
        """Test: sod rejects same user."""
        SegregationOfDutiesRule.objects.create(
            code="T1",
            name="Test Rule",
            module="test",
            transaction_type="voucher",
            first_role="preparer",
            second_role="approver",
            same_user_forbidden=True,
        )
        with self.assertRaises(ValidationError):
            enforce_sod(
                module="test",
                transaction_type="voucher",
                role_users={"preparer": self.u1, "approver": self.u1},
            )

    def test_sod_allows_different_users(self):
        """Test: sod allows different users."""
        SegregationOfDutiesRule.objects.create(
            code="T2",
            name="Test Rule 2",
            module="test",
            transaction_type="voucher",
            first_role="preparer",
            second_role="approver",
            same_user_forbidden=True,
        )
        self.assertTrue(
            enforce_sod(
                module="test",
                transaction_type="voucher",
                role_users={"preparer": self.u1, "approver": self.u2},
            )
        )
