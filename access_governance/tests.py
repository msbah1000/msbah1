"""Module: tests.
"""
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from organizations.models import OrganizationUnit
from access_governance.models import PrivilegedAccessGrant, AccessDelegation
from access_governance.services import approve_privileged_access


class AccessGovernanceTests(TestCase):
    """AccessGovernanceTests."""
    def setUp(self):
        """setUp."""
        self.org = OrganizationUnit.objects.create(
            code="AG37", name="Access Governance", unit_type="department", be_code="33"
        )
        self.org2 = OrganizationUnit.objects.create(
            code="AG38", name="Other BE", unit_type="department", be_code="32"
        )
        self.u1 = User.objects.create_user(username="ag1", password="Passw0rd!!", organization=self.org)
        self.u2 = User.objects.create_user(username="ag2", password="Passw0rd!!", organization=self.org)
        self.u3 = User.objects.create_user(username="ag3", password="Passw0rd!!", organization=self.org2)

    def test_requester_cannot_approve_privileged_access(self):
        """Test: requester cannot approve privileged access."""
        grant = PrivilegedAccessGrant.objects.create(
            user=self.u1, organization=self.org, role_name="Treasury Administrator",
            justification="Test", valid_from=timezone.now(),
            valid_to=timezone.now()+timezone.timedelta(hours=2),
            requested_by=self.u1
        )
        with self.assertRaises(ValidationError):
            approve_privileged_access(grant, self.u1)

    def test_cross_be_delegation_rejected(self):
        """Test: cross be delegation rejected."""
        delegation = AccessDelegation(
            delegator=self.u1, delegate=self.u3, organization=self.org,
            role_name="Voucher Approver", reason="Test",
            starts_at=timezone.now(),
            ends_at=timezone.now()+timezone.timedelta(hours=1)
        )
        with self.assertRaises(ValidationError):
            delegation.full_clean()
