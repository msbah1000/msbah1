"""Module: tests.
"""
from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal
from coa.models import (
    ChartOfAccountsVersion, Account, AccountingDimension,
    ClassificationCrosswalk, CodingBlockTemplate, GovernmentCodingBlock,
)
from organizations.models import OrganizationUnit


class ChartOfAccountsTest(TestCase):
    """ChartOfAccountsTest."""
    def setUp(self):
        """setUp."""
        self.version = ChartOfAccountsVersion.objects.create(
            code="COA-2026", name="COA 2026", effective_from="2026-01-01", status="active",
        )
        self.org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )

    def test_create_expense_account(self):
        """Test: create expense account."""
        acct = Account.objects.create(
            code="6101", name="Goods and Services", account_type="expense",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.assertEqual(acct.normal_balance, "debit")
        self.assertTrue(acct.posting_allowed)

    def test_create_revenue_account(self):
        """Test: create revenue account."""
        acct = Account.objects.create(
            code="4101", name="Tax Revenue", account_type="revenue",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        acct.full_clean()
        self.assertEqual(acct.normal_balance, "credit")

    def test_control_account_cannot_allow_manual_posting(self):
        """Test: control account cannot allow manual posting."""
        with self.assertRaises(ValidationError):
            acct = Account(
                code="2101", name="AP Control", account_type="liability",
                posting_allowed=True, active=True, coa_version=self.version,
                is_control_account=True, allow_manual_posting=True,
            )
            acct.full_clean()

    def test_account_hierarchy(self):
        """Test: account hierarchy."""
        parent = Account.objects.create(
            code="6100", name="Expenses", account_type="expense",
            posting_allowed=False, active=True, coa_version=self.version,
        )
        child = Account.objects.create(
            code="6101", name="Goods and Services", account_type="expense",
            posting_allowed=True, active=True, coa_version=self.version, parent=parent,
        )
        self.assertEqual(child.parent, parent)
        self.assertIn(child, parent.children.all())

    def test_account_cannot_be_own_parent(self):
        """Test: account cannot be own parent."""
        acct = Account.objects.create(
            code="6100", name="Expenses", account_type="expense",
            posting_allowed=False, active=True, coa_version=self.version,
        )
        acct.parent = acct
        with self.assertRaises(ValidationError):
            acct.full_clean()

    def test_create_accounting_dimension(self):
        """Test: create accounting dimension."""
        dim = AccountingDimension.objects.create(
            dimension_type="fund", code="F001", name="Consolidated Fund",
            organization=None, active=True,
        )
        self.assertEqual(dim.dimension_type, "fund")
        self.assertIsNone(dim.organization)

    def test_dimension_mda_scoped(self):
        """Test: dimension mda scoped."""
        dim = AccountingDimension.objects.create(
            dimension_type="cost_centre", code="CC01", name="Admin CC",
            organization=self.org, active=True,
        )
        self.assertEqual(dim.organization, self.org)

    def test_dimension_parent_same_type(self):
        """Test: dimension parent same type."""
        parent = AccountingDimension.objects.create(
            dimension_type="function", code="FUNC01", name="Education",
            active=True,
        )
        child = AccountingDimension.objects.create(
            dimension_type="function", code="FUNC01-01", name="Primary Education",
            parent=parent, active=True,
        )
        self.assertEqual(child.parent.dimension_type, "function")

    def test_dimension_parent_different_type_rejected(self):
        """Test: dimension parent different type rejected."""
        parent = AccountingDimension.objects.create(
            dimension_type="fund", code="F001", name="Fund",
            active=True,
        )
        child = AccountingDimension(
            dimension_type="function", code="FUNC01", name="Func",
            parent=parent, active=True,
        )
        with self.assertRaises(ValidationError):
            child.full_clean()

    def test_classification_crosswalk(self):
        """Test: classification crosswalk."""
        acct = Account.objects.create(
            code="6101", name="Goods and Services", account_type="expense",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        cw = ClassificationCrosswalk.objects.create(
            mapping_type="gfs", source_code="6101", target_code="GFS-22",
            account=acct, active=True,
        )
        self.assertEqual(cw.account, acct)
        self.assertIsNone(cw.dimension)

    def test_crosswalk_must_be_account_or_dimension_not_both(self):
        """Test: crosswalk must be account or dimension not both."""
        acct = Account.objects.create(
            code="6101", name="Goods and Services", account_type="expense",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        dim = AccountingDimension.objects.create(
            dimension_type="fund", code="F001", name="Fund", active=True,
        )
        cw = ClassificationCrosswalk(
            mapping_type="gfs", source_code="X", target_code="Y",
            account=acct, dimension=dim, active=True,
        )
        with self.assertRaises(ValidationError):
            cw.full_clean()

    def test_coding_block_template(self):
        """Test: coding block template."""
        tpl = CodingBlockTemplate.objects.create(
            code="CB-EXP", name="Expense Coding", module="payables",
            transaction_type="invoice", require_fund=True, require_economic=True,
            active=True,
        )
        self.assertTrue(tpl.require_fund)
        self.assertTrue(tpl.require_economic)

    def test_government_coding_block(self):
        """Test: government coding block."""
        acct = Account.objects.create(
            code="6101", name="Goods and Services", account_type="expense",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        fund = AccountingDimension.objects.create(
            dimension_type="fund", code="F001", name="Consolidated Fund", active=True,
        )
        economic = AccountingDimension.objects.create(
            dimension_type="economic", code="ECO01", name="Goods", active=True,
        )
        cb = GovernmentCodingBlock.objects.create(
            organization=self.org, account=acct, fund=fund, economic=economic,
            active=True,
        )
        self.assertEqual(cb.code_string.split(".")[0], "BE05")
        self.assertEqual(cb.account.code, "6101")

    def test_government_coding_block_requires_fund(self):
        """Test: government coding block requires fund."""
        acct = Account.objects.create(
            code="6101", name="Goods and Services", account_type="expense",
            posting_allowed=True, active=True, coa_version=self.version,
            requires_fund=True,
        )
        cb = GovernmentCodingBlock(
            organization=self.org, account=acct, active=True,
        )
        with self.assertRaises(ValidationError):
            cb.full_clean()
