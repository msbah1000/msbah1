"""Module: tests.
"""
from django.test import TestCase
from django.core.exceptions import ValidationError
from organizations.models import OrganizationUnit


class OrganizationUnitTest(TestCase):
    """OrganizationUnitTest."""
    def test_create_agd_under_finance(self):
        """Test: create agd under finance."""
        finance = OrganizationUnit.objects.create(
            code="12", name="Ministry of Finance", unit_type="ministry", be_code="01",
        )
        agd = OrganizationUnit.objects.create(
            code="03", name="Accountant General's Department", unit_type="department",
            parent=finance,
        )
        self.assertTrue(agd.is_agd)
        self.assertIsNone(agd.be_code)
        self.assertEqual(agd.parent.be_code, "01")

    def test_create_mda(self):
        """Test: create mda."""
        org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        self.assertFalse(org.is_agd)
        self.assertEqual(org.be_code, "05")

    def test_be_code_unique(self):
        """Test: be code unique."""
        OrganizationUnit.objects.create(
            code="BE01", name="Ministry One", unit_type="ministry", be_code="01",
        )
        with self.assertRaises(Exception):
            OrganizationUnit.objects.create(
                code="BE02", name="Ministry Two", unit_type="ministry", be_code="01",
            )

    def test_code_unique(self):
        """Test: code unique."""
        OrganizationUnit.objects.create(
            code="BE01", name="Ministry One", unit_type="ministry", be_code="01",
        )
        with self.assertRaises(Exception):
            OrganizationUnit.objects.create(
                code="BE01", name="Ministry One Dup", unit_type="ministry", be_code="02",
            )

    def test_hierarchy_parent_child(self):
        """Test: hierarchy parent child."""
        parent = OrganizationUnit.objects.create(
            code="BE01", name="Parent Ministry", unit_type="ministry", be_code="01",
        )
        child = OrganizationUnit.objects.create(
            code="BE01-D1", name="Directorate", unit_type="directorate",
            be_code="02", parent=parent,
        )
        self.assertEqual(child.parent, parent)
        self.assertIn(child, parent.children.all())

    def test_str_representation(self):
        """Test: str representation."""
        org = OrganizationUnit.objects.create(
            code="BE01", name="Test Ministry", unit_type="ministry", be_code="01",
        )
        self.assertEqual(str(org), "BE 01 - Test Ministry")
