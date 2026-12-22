"""Module: tests phase36.
"""
from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import User
from organizations.models import OrganizationUnit
from internal_controls.models import SegregationOfDutiesRule
from internal_controls.services import enforce_sod


class LiveControlEnforcementTests(TestCase):
    """LiveControlEnforcementTests."""
    def setUp(self):
        """setUp."""
        self.org = OrganizationUnit.objects.create(
            code="PH36", name="Phase 36 Test", unit_type="department", be_code="34"
        )
        self.a = User.objects.create_user(username="ph36a", password="Passw0rd!!", organization=self.org)
        self.b = User.objects.create_user(username="ph36b", password="Passw0rd!!", organization=self.org)

    def test_live_sod_rule_blocks_same_user(self):
        """Test: live sod rule blocks same user."""
        SegregationOfDutiesRule.objects.create(
            code="PH36-SOD", name="Phase 36 SoD",
            module="ledger", transaction_type="journal",
            first_role="approver", second_role="poster",
            same_user_forbidden=True, active=True,
        )
        with self.assertRaises(ValidationError):
            enforce_sod(
                module="ledger", transaction_type="journal",
                role_users={"approver": self.a, "poster": self.a},
            )
