"""Module: tests.
"""
from django.core.exceptions import ValidationError
from django.test import TestCase
from audit.models import AuditLog

class AuditIntegrityTests(TestCase):
    """AuditIntegrityTests."""
    def test_hash_chain_and_immutability(self):
        """Test: hash chain and immutability."""
        a=AuditLog.objects.create(action="create",module="test",record_reference="1",description="first")
        b=AuditLog.objects.create(action="update",module="test",record_reference="1",description="second")
        self.assertTrue(a.event_hash)
        self.assertEqual(b.previous_hash,a.event_hash)

        b.description="changed"
        with self.assertRaises(ValidationError):
            b.save()

        with self.assertRaises(ValidationError):
            a.delete()
