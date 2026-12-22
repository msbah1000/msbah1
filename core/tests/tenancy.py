"""Module: tenancy.
"""
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth.models import Group
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear
from core.tenancy import (
    tenant_queryset, is_agd_user, require_tenant, is_mda_user,
    force_instance_tenant,
)


class TenancyTest(TestCase):
    """TenancyTest."""
    def setUp(self):
        """setUp."""
        self.finance = OrganizationUnit.objects.create(
            code="12", name="Ministry of Finance", unit_type="ministry", be_code="01",
        )
        self.agd = OrganizationUnit.objects.create(
            code="03", name="Accountant General's Department", unit_type="department",
            parent=self.finance,
        )
        self.mda = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        self.be00 = OrganizationUnit.objects.create(
            code="BE00", name="Treasury - Central Payment Processing", unit_type="department",
            be_code="00", is_payment_centre=True,
        )
        self.fy = FiscalYear.objects.create(
            name="2026", start_date="2026-01-01", end_date="2026-12-31", is_current=True
        )
        self.superuser = User.objects.create_superuser("su", "su@test.gov.gm", "pass")
        self.agd_user = User.objects.create_user("agd1", "agd1@test.gov.gm", "pass")
        self.agd_user.organization = self.agd
        self.agd_user.save()
        self.mda_user = User.objects.create_user("mda1", "mda1@test.gov.gm", "pass")
        self.mda_user.organization = self.mda
        self.mda_user.save()
        self.be00_user = User.objects.create_user("be00", "be00@test.gov.gm", "pass")
        self.be00_user.organization = self.be00
        self.be00_user.save()
        self.noorg_user = User.objects.create_user("noorg", "noorg@test.gov.gm", "pass")

    def test_is_agd_user(self):
        """Test: is agd user."""
        self.assertTrue(is_agd_user(self.superuser))
        self.assertTrue(is_agd_user(self.agd_user))
        self.assertFalse(is_agd_user(self.mda_user))
        self.assertFalse(is_agd_user(self.be00_user))

    def test_is_mda_user(self):
        """Test: is mda user."""
        self.assertTrue(is_mda_user(self.mda_user))
        self.assertFalse(is_mda_user(self.agd_user))
        self.assertFalse(is_mda_user(self.be00_user))

    def test_is_payment_centre_user(self):
        """Test: is payment centre user."""
        from core.tenancy import is_payment_centre_user
        self.assertTrue(is_payment_centre_user(self.superuser))
        self.assertTrue(is_payment_centre_user(self.be00_user))
        self.assertFalse(is_payment_centre_user(self.agd_user))
        self.assertFalse(is_payment_centre_user(self.mda_user))

    def test_require_tenant_raises_for_no_org(self):
        """Test: require tenant raises for no org."""
        from django.core.exceptions import PermissionDenied
        with self.assertRaises(PermissionDenied):
            require_tenant(self.noorg_user)

    def test_tenant_queryset_scopes_mda(self):
        """Test: tenant queryset scopes mda."""
        from budget.models import BudgetVersion, BudgetLine
        from coa.models import Account
        ver = BudgetVersion.objects.create(
            name="Test", fiscal_year=self.fy, version_type="approved",
            status="approved", created_by=self.superuser,
        )
        acct = Account.objects.create(code="6101", name="Goods", account_type="expense", posting_allowed=True, active=True)
        BudgetLine.objects.create(version=ver, organization=self.agd, account=acct, approved_amount=100)
        BudgetLine.objects.create(version=ver, organization=self.mda, account=acct, approved_amount=100)
        qs = tenant_queryset(BudgetLine.objects.all(), self.mda_user)
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first().organization.code, "BE05")

    def test_tenant_queryset_superuser_sees_all(self):
        """Test: tenant queryset superuser sees all."""
        qs = tenant_queryset(OrganizationUnit.objects.all(), self.superuser)
        self.assertEqual(qs.count(), 4)

    def test_force_instance_tenant_sets_mda_org(self):
        """Test: force instance tenant sets mda org."""
        instance = OrganizationUnit(code="BE99", name="Temp", unit_type="ministry")
        result = force_instance_tenant(instance, self.mda_user)
        self.assertEqual(result.organization, self.mda)
