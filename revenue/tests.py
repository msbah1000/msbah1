"""Module: tests.
"""
from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear
from coa.models import Account, ChartOfAccountsVersion
from revenue.models import RevenueCategory, RevenueSource, Payer, RevenueAssessment
from revenue.models import RevenueCollection


class RevenueTest(TestCase):
    """RevenueTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("revuser", "rev@test.gov.gm", "pass")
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
        self.revenue_acct = Account.objects.create(
            code="4101", name="Tax Revenue", account_type="revenue",
            posting_allowed=True, active=True, coa_version=self.version,
        )

    def test_revenue_category_create(self):
        """Test: revenue category create."""
        cat = RevenueCategory.objects.create(
            code="TAX-01", name="Income Tax", category_type="tax",
            revenue_account=self.revenue_acct, active=True,
        )
        self.assertEqual(cat.category_type, "tax")
        self.assertEqual(cat.revenue_account.code, "4101")

    def test_revenue_category_code_unique(self):
        """Test: revenue category code unique."""
        RevenueCategory.objects.create(
            code="TAX-01", name="Original", category_type="tax",
            revenue_account=self.revenue_acct, active=True,
        )
        with self.assertRaises(Exception):
            RevenueCategory.objects.create(
                code="TAX-01", name="Dup", category_type="tax",
                revenue_account=self.revenue_acct, active=True,
            )

    def test_revenue_source_create(self):
        """Test: revenue source create."""
        cat = RevenueCategory.objects.create(
            code="TAX-01", name="Income Tax", category_type="tax",
            revenue_account=self.revenue_acct, active=True,
        )
        source = RevenueSource.objects.create(
            code="SRC-001", name="PAYE", category=cat, organization=self.org,
            default_amount=Decimal("50000.00"), active=True,
        )
        self.assertEqual(source.category, cat)
        self.assertEqual(source.organization, self.org)

    def test_revenue_source_code_unique(self):
        """Test: revenue source code unique."""
        cat = RevenueCategory.objects.create(
            code="TAX-01", name="Income Tax", category_type="tax",
            revenue_account=self.revenue_acct, active=True,
        )
        RevenueSource.objects.create(
            code="SRC-001", name="PAYE", category=cat, organization=self.org,
            active=True,
        )
        with self.assertRaises(Exception):
            RevenueSource.objects.create(
                code="SRC-001", name="Dup", category=cat, organization=self.org,
                active=True,
            )

    def test_payer_create(self):
        """Test: payer create."""
        payer = Payer.objects.create(
            payer_code="PAYER-001", payer_type="business", name="Test Business Ltd",
            tax_id="TIN-001",
        )
        self.assertEqual(payer.payer_code, "PAYER-001")

    def test_payer_code_unique(self):
        """Test: payer code unique."""
        Payer.objects.create(
            payer_code="PAYER-001", payer_type="business", name="Original Ltd",
        )
        with self.assertRaises(Exception):
            Payer.objects.create(
                payer_code="PAYER-001", payer_type="business", name="Dup Ltd",
            )

    def test_revenue_assessment_create(self):
        """Test: revenue assessment create."""
        payer = Payer.objects.create(
            payer_code="PAYER-001", payer_type="business", name="Test Business Ltd",
        )
        cat = RevenueCategory.objects.create(
            code="TAX-01", name="Income Tax", category_type="tax",
            revenue_account=self.revenue_acct, active=True,
        )
        source = RevenueSource.objects.create(
            code="SRC-001", name="PAYE", category=cat, organization=self.org,
            active=True,
        )
        assessment = RevenueAssessment.objects.create(
            reference="REV-ASMT-2026-0001", payer=payer, revenue_source=source,
            organization=self.org, fiscal_year=self.fy,
            assessment_date=date(2026, 2, 1), due_date=date(2026, 3, 1),
            description="Annual tax", amount_due=Decimal("500000.00"),
            status="draft", created_by=self.user,
        )
        self.assertIsNotNone(assessment.reference)
        self.assertTrue(assessment.reference.startswith("REV-ASMT-"))
        self.assertEqual(assessment.outstanding_amount, Decimal("500000.00"))

    def test_revenue_assessment_amount_due_positive(self):
        """Test: revenue assessment amount due positive."""
        payer = Payer.objects.create(
            payer_code="PAYER-001", payer_type="business", name="Test Business Ltd",
        )
        cat = RevenueCategory.objects.create(
            code="TAX-01", name="Income Tax", category_type="tax",
            revenue_account=self.revenue_acct, active=True,
        )
        source = RevenueSource.objects.create(
            code="SRC-001", name="PAYE", category=cat, organization=self.org,
            active=True,
        )
        asmt = RevenueAssessment(
            reference="REV-ASMT-2026-0002", payer=payer, revenue_source=source,
            organization=self.org, fiscal_year=self.fy,
            assessment_date=date(2026, 2, 1), amount_due=Decimal("-100.00"),
            status="draft", created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            asmt.full_clean()

    def test_revenue_collection_create(self):
        """Test: revenue collection create."""
        payer = Payer.objects.create(
            payer_code="PAYER-001", payer_type="business", name="Test Business Ltd",
        )
        cat = RevenueCategory.objects.create(
            code="TAX-01", name="Income Tax", category_type="tax",
            revenue_account=self.revenue_acct, active=True,
        )
        source = RevenueSource.objects.create(
            code="SRC-001", name="PAYE", category=cat, organization=self.org,
            active=True,
        )
        assessment = RevenueAssessment.objects.create(
            reference="REV-ASMT-2026-0003", payer=payer, revenue_source=source,
            organization=self.org, fiscal_year=self.fy,
            assessment_date=date(2026, 2, 1), due_date=date(2026, 3, 1),
            description="Annual tax", amount_due=Decimal("500000.00"),
            status="issued", created_by=self.user,
        )
        collection = RevenueCollection.objects.create(
            reference="REV-COLL-2026-0001", assessment=assessment,
            collection_date=date(2026, 2, 15), amount=Decimal("200000.00"),
            payment_method="bank", collected_by=self.user,
        )
        self.assertEqual(collection.amount, Decimal("200000.00"))
        assessment.amount_paid = Decimal("200000.00")
        assessment.save()
        assessment.refresh_from_db()
        self.assertEqual(assessment.amount_paid, Decimal("200000.00"))
