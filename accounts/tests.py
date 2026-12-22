"""Module: tests.
"""
from django.contrib.auth.models import Group
from django.test import TestCase
from accounts.models import User
from accounts.services import user_has_role

class CanonicalRoleTests(TestCase):
    """CanonicalRoleTests."""
    def test_django_group_is_canonical_authorization_source(self):
        """Test: django group is canonical authorization source."""
        user=User.objects.create_user(username="roleuser",password="Passw0rd!!")
        group=Group.objects.create(name="MDA Voucher Approver 1")
        user.groups.add(group)
        self.assertTrue(user_has_role(user,"MDA Voucher Approver 1"))
        self.assertFalse(user_has_role(user,"AGD Voucher Approver 1"))
