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
from budget.models import BudgetVersion, BudgetLine
from procurement.models import Supplier, PurchaseOrder, PurchaseRequisition
from commitments.models import Commitment
from contracts.models import (
    Contract, ContractMilestone, ContractGuarantee, ContractVariation,
    ContractExtension, ContractClaim, ContractDispute, PaymentCertificate,
    SupplierPerformanceReview, FrameworkAgreement, FrameworkSupplier,
)


class ContractsTest(TestCase):
    """ContractsTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("ctuser", "ct@test.gov.gm", "pass")
        self.org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        self.fy = FiscalYear.objects.create(
            name="2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            is_current=True, is_closed=False,
        )
        self.supplier = Supplier.objects.create(
            supplier_code="SUP-CT", legal_name="Contract Supplier Ltd",
            tax_id="TIN-CT", status="active",
            bank_name="CBG", bank_account_name="Contract Supplier",
            bank_account_number="SUP-CT-ACC",
        )
        self.version = ChartOfAccountsVersion.objects.create(
            code="COA-2026", name="COA 2026", effective_from="2026-01-01", status="active",
        )
        self.expense_acct = Account.objects.create(
            code="6101", name="Goods and Services", account_type="expense",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.budget_ver = BudgetVersion.objects.create(
            name="CBMS 2026", fiscal_year=self.fy, version_type="approved",
            status="approved", created_by=self.user,
        )
        self.budget_line = BudgetLine.objects.create(
            version=self.budget_ver, organization=self.org, account=self.expense_acct,
            approved_amount=Decimal("2000000.00"),
        )
        self.commitment = Commitment.objects.create(
            reference="COM-CT-001", organization=self.org, fiscal_year=self.fy,
            budget_line=self.budget_line, commitment_type="purchase",
            description="Test commitment", amount=Decimal("2000000.00"),
            status="approved", created_by=self.user,
        )
        self.requisition = PurchaseRequisition.objects.create(
            reference="PR-CT-001", organization=self.org, fiscal_year=self.fy,
            budget_line=self.budget_line, purpose="Office supplies",
            requested_by=self.user, status="approved",
            total_amount=Decimal("1000000.00"), commitment=self.commitment,
        )
        self.po = PurchaseOrder.objects.create(
            reference="PO-CT-001", supplier=self.supplier, organization=self.org,
            order_date=date(2026, 2, 1), expected_delivery_date=date(2026, 3, 1),
            total_amount=Decimal("1000000.00"), status="approved",
            created_by=self.user, commitment=self.commitment,
            requisition=self.requisition,
        )

    def test_contract_create(self):
        """Test: contract create."""
        contract = Contract.objects.create(
            reference="CON-2026-0001", purchase_order=self.po, supplier=self.supplier,
            organization=self.org, title="Office Supplies Contract",
            contract_type="goods", contract_value=Decimal("1000000.00"),
            start_date=date(2026, 2, 1), end_date=date(2026, 12, 31),
            contract_manager=self.user,
        )
        self.assertEqual(contract.reference, "CON-2026-0001")
        self.assertEqual(contract.revised_value, Decimal("1000000.00"))

    def test_contract_end_before_start_rejected(self):
        """Test: contract end before start rejected."""
        with self.assertRaises(ValidationError):
            Contract.objects.create(
                reference="CON-2026-0002", supplier=self.supplier, organization=self.org,
                title="Bad", contract_type="goods", contract_value=Decimal("1000.00"),
                start_date=date(2026, 3, 1), end_date=date(2026, 2, 1),
                contract_manager=self.user,
            ).full_clean()

    def test_contract_reference_unique(self):
        """Test: contract reference unique."""
        Contract.objects.create(
            reference="CON-2026-0001", purchase_order=self.po, supplier=self.supplier,
            organization=self.org, title="Original", contract_type="goods",
            contract_value=Decimal("1000.00"), start_date=date(2026, 2, 1),
            end_date=date(2026, 3, 1), contract_manager=self.user,
        )
        with self.assertRaises(Exception):
            Contract.objects.create(
                reference="CON-2026-0001", supplier=self.supplier, organization=self.org,
                title="Dup", contract_type="goods", contract_value=Decimal("1000.00"),
                start_date=date(2026, 2, 1), end_date=date(2026, 3, 1),
                contract_manager=self.user,
            )

    def test_contract_milestone_create(self):
        """Test: contract milestone create."""
        contract = Contract.objects.create(
            reference="CON-2026-0003", supplier=self.supplier, organization=self.org,
            title="Milestone Contract", contract_type="services",
            contract_value=Decimal("500000.00"), start_date=date(2026, 2, 1),
            end_date=date(2026, 12, 31), contract_manager=self.user,
        )
        milestone = ContractMilestone.objects.create(
            contract=contract, sequence=1, title="Design",
            due_date=date(2026, 4, 1), value=Decimal("100000.00"),
        )
        self.assertEqual(milestone.sequence, 1)

    def test_contract_guarantee_expiry_before_issue_rejected(self):
        """Test: contract guarantee expiry before issue rejected."""
        contract = Contract.objects.create(
            reference="CON-2026-0004", supplier=self.supplier, organization=self.org,
            title="Guarantee Contract", contract_type="works",
            contract_value=Decimal("500000.00"), start_date=date(2026, 2, 1),
            end_date=date(2026, 12, 31), contract_manager=self.user,
        )
        with self.assertRaises(ValidationError):
            ContractGuarantee.objects.create(
                contract=contract, guarantee_type="performance", issuer="Bank",
                reference_number="GUAR-001", amount=Decimal("50000.00"),
                issue_date=date(2026, 2, 1), expiry_date=date(2026, 1, 1),
            ).full_clean()

    def test_contract_variation_create(self):
        """Test: contract variation create."""
        contract = Contract.objects.create(
            reference="CON-2026-0005", supplier=self.supplier, organization=self.org,
            title="Variation Contract", contract_type="goods",
            contract_value=Decimal("500000.00"), start_date=date(2026, 2, 1),
            end_date=date(2026, 12, 31), contract_manager=self.user,
        )
        var = ContractVariation.objects.create(
            reference="VAR-2026-0001", contract=contract, description="Add scope",
            amount_change=Decimal("50000.00"), reason="Scope change",
            status="submitted", requested_by=self.user,
        )
        self.assertEqual(var.amount_change, Decimal("50000.00"))

    def test_contract_extension_new_end_must_be_later(self):
        """Test: contract extension new end must be later."""
        contract = Contract.objects.create(
            reference="CON-2026-0006", supplier=self.supplier, organization=self.org,
            title="Extension Contract", contract_type="goods",
            contract_value=Decimal("500000.00"), start_date=date(2026, 2, 1),
            end_date=date(2026, 12, 31), contract_manager=self.user,
        )
        with self.assertRaises(ValidationError):
            ContractExtension.objects.create(
                reference="EXT-2026-0001", contract=contract,
                old_end_date=date(2026, 12, 31), new_end_date=date(2026, 12, 31),
                reason="Extend", requested_by=self.user,
            ).full_clean()

    def test_contract_claim_create(self):
        """Test: contract claim create."""
        contract = Contract.objects.create(
            reference="CON-2026-0007", supplier=self.supplier, organization=self.org,
            title="Claim Contract", contract_type="services",
            contract_value=Decimal("500000.00"), start_date=date(2026, 2, 1),
            end_date=date(2026, 12, 31), contract_manager=self.user,
        )
        claim = ContractClaim.objects.create(
            reference="CLAIM-2026-0001", contract=contract, claim_type="delay",
            amount=Decimal("10000.00"), description="Delay due to weather",
            submitted_date=date(2026, 3, 1),
        )
        self.assertEqual(claim.claim_type, "delay")

    def test_contract_dispute_create(self):
        """Test: contract dispute create."""
        contract = Contract.objects.create(
            reference="CON-2026-0008", supplier=self.supplier, organization=self.org,
            title="Dispute Contract", contract_type="works",
            contract_value=Decimal("500000.00"), start_date=date(2026, 2, 1),
            end_date=date(2026, 12, 31), contract_manager=self.user,
        )
        dispute = ContractDispute.objects.create(
            reference="DISP-2026-0001", contract=contract,
            opened_date=date(2026, 3, 1), subject="Payment dispute",
            description="Disputed invoice", amount_in_dispute=Decimal("50000.00"),
        )
        self.assertEqual(dispute.amount_in_dispute, Decimal("50000.00"))

    def test_payment_certificate_certified_must_equal_gross_less_retention_deductions(self):
        """Test: payment certificate certified must equal gross less retention deductions."""
        contract = Contract.objects.create(
            reference="CON-2026-0009", supplier=self.supplier, organization=self.org,
            title="Cert Contract", contract_type="works",
            contract_value=Decimal("500000.00"), start_date=date(2026, 2, 1),
            end_date=date(2026, 12, 31), contract_manager=self.user,
        )
        with self.assertRaises(ValidationError):
            PaymentCertificate.objects.create(
                reference="PC-2026-0001", contract=contract,
                certificate_date=date(2026, 3, 1), gross_amount=Decimal("100000.00"),
                retention_amount=Decimal("10000.00"), deductions_amount=Decimal("5000.00"),
                certified_amount=Decimal("90000.00"), certified_by=self.user,
            ).full_clean()

    def test_supplier_performance_review_score_range(self):
        """Test: supplier performance review score range."""
        contract = Contract.objects.create(
            reference="CON-2026-0010", supplier=self.supplier, organization=self.org,
            title="Review Contract", contract_type="goods",
            contract_value=Decimal("500000.00"), start_date=date(2026, 2, 1),
            end_date=date(2026, 12, 31), contract_manager=self.user,
        )
        with self.assertRaises(ValidationError):
            SupplierPerformanceReview.objects.create(
                contract=contract, review_date=date(2026, 3, 1),
                quality_score=Decimal("101.00"), delivery_score=Decimal("80.00"),
                compliance_score=Decimal("80.00"), responsiveness_score=Decimal("80.00"),
                reviewed_by=self.user,
            ).full_clean()

    def test_framework_agreement_end_before_start_rejected(self):
        """Test: framework agreement end before start rejected."""
        with self.assertRaises(ValidationError):
            FrameworkAgreement.objects.create(
                reference="FA-2026-0001", title="Framework",
                organization=self.org, start_date=date(2026, 3, 1),
                end_date=date(2026, 2, 1), ceiling_value=Decimal("1000000.00"),
                created_by=self.user,
            ).full_clean()

    def test_framework_supplier_unique_together(self):
        """Test: framework supplier unique together."""
        fa = FrameworkAgreement.objects.create(
            reference="FA-2026-0002", title="Framework 2", organization=self.org,
            start_date=date(2026, 2, 1), end_date=date(2026, 12, 31),
            ceiling_value=Decimal("1000000.00"), created_by=self.user,
        )
        FrameworkSupplier.objects.create(
            framework=fa, supplier=self.supplier, category="Office Supplies",
            ceiling_amount=Decimal("500000.00"), active=True,
        )
        with self.assertRaises(Exception):
            FrameworkSupplier.objects.create(
                framework=fa, supplier=self.supplier, category="Dup",
                ceiling_amount=Decimal("100000.00"), active=True,
            ).full_clean()
