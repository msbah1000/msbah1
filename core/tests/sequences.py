"""Module: sequences.
"""
from datetime import date
from django.test import TestCase
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear
from core.models import SystemSequence


class SequenceTests(TestCase):
    """SequenceTests."""
    def setUp(self):
        """setUp."""
        self.be = OrganizationUnit.objects.create(
            code="M01", name="MDA One", unit_type="ministry", be_code="01",
        )
        self.fy = FiscalYear.objects.create(
            name="2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            is_current=True,
        )

    def test_sequence_is_monotonic_and_be_specific(self):
        """Test: sequence is monotonic and be specific."""
        a = SystemSequence.next_reference(
            fiscal_year=self.fy, organization=self.be, document_type="PV",
        )
        b = SystemSequence.next_reference(
            fiscal_year=self.fy, organization=self.be, document_type="PV",
        )
        self.assertNotEqual(a, b)
        self.assertTrue(a.endswith("0000001"))
        self.assertTrue(b.endswith("0000002"))
        self.assertIn("BE01", a)
