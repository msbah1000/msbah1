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
from treasury.models import GovernmentBankAccount
from revenue_admin.models import (
    Taxpayer, RevenueType, TaxDeclaration, TaxAssessment, RevenuePayment,
    PaymentAllocation, RevenueArrear, RevenueRefund, RevenueExemption,
    CustomsEntry, NonTaxRevenueBill, RevenueForecast, RevenueBankReconciliation,
)


class RevenueAdminTest(TestCase):
    """RevenueAdminTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("rauser", "ra@test.gov.gm", "pass")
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
        self.bank_acct = Account.objects.create(
            code="1101", name="TSB Main", account_type="asset",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.tsa = GovernmentBankAccount.objects.create(
            account_code="TSA-RA", bank_name="Central Bank", account_name="TSB Revenue",
            account_number="RA-123", currency="GMD", account_type="tsa",
            organization=self.org, current_balance=Decimal("5000000.00"),
            gl_account=self.bank_acct, is_primary_treasury_account=True,
            is_tsa_member=True, status="active",
        )

    def test_taxpayer_create(self):
        """Test: taxpayer create."""
        tp = Taxpayer.objects.create(
            taxpayer_number="TP-001", name="John Doe",
            taxpayer_type="individual", national_id="NG-001", active=True,
        )
        self.assertEqual(tp.taxpayer_number, "TP-001")

    def test_taxpayer_number_unique(self):
        """Test: taxpayer number unique."""
        Taxpayer.objects.create(
            taxpayer_number="TP-001", name="Original", taxpayer_type="company",
        )
        with self.assertRaises(Exception):
            Taxpayer.objects.create(
                taxpayer_number="TP-001", name="Dup", taxpayer_type="company",
            ).full_clean()

    def test_revenue_type_create(self):
        """Test: revenue type create."""
        rt = RevenueType.objects.create(
            code="VAT", name="Value Added Tax", category="vat",
            revenue_account=self.revenue_acct, default_penalty_rate=Decimal("0.0500"),
            active=True,
        )
        self.assertEqual(rt.code, "VAT")

    def test_revenue_type_code_unique(self):
        """Test: revenue type code unique."""
        RevenueType.objects.create(
            code="VAT", name="Original", category="vat",
            revenue_account=self.revenue_acct, active=True,
        )
        with self.assertRaises(Exception):
            RevenueType.objects.create(
                code="VAT", name="Dup", category="vat", revenue_account=self.revenue_acct,
            ).full_clean()

    def test_tax_declaration_create(self):
        """Test: tax declaration create."""
        tp = Taxpayer.objects.create(
            taxpayer_number="TP-002", name="Company Ltd",
            taxpayer_type="company", active=True,
        )
        rt = RevenueType.objects.create(
            code="CIT", name="Corporate Tax", category="income_tax",
            revenue_account=self.revenue_acct, active=True,
        )
        decl = TaxDeclaration.objects.create(
            reference="DECL-2026-0001", taxpayer=tp, revenue_type=rt,
            fiscal_year=self.fy, period_label="Q1 2026",
            declaration_date=date(2026, 4, 1), declared_base=Decimal("1000000.00"),
            declared_tax=Decimal("150000.00"), status="draft", submitted_by=self.user,
        )
        self.assertEqual(decl.reference, "DECL-2026-0001")

    def test_tax_declaration_reference_unique(self):
        """Test: tax declaration reference unique."""
        tp = Taxpayer.objects.create(
            taxpayer_number="TP-003", name="Dup Co", taxpayer_type="company", active=True,
        )
        rt = RevenueType.objects.create(
            code="CIT2", name="Corp Tax 2", category="income_tax",
            revenue_account=self.revenue_acct, active=True,
        )
        TaxDeclaration.objects.create(
            reference="DECL-2026-0001", taxpayer=tp, revenue_type=rt,
            fiscal_year=self.fy, period_label="Q1", declaration_date=date(2026, 4, 1),
            declared_base=Decimal("1000.00"), declared_tax=Decimal("100.00"),
            submitted_by=self.user,
        )
        tp2 = Taxpayer.objects.create(
            taxpayer_number="TP-004", name="Dup Co 2", taxpayer_type="company", active=True,
        )
        with self.assertRaises(Exception):
            TaxDeclaration.objects.create(
                reference="DECL-2026-0001", taxpayer=tp2, revenue_type=rt,
                fiscal_year=self.fy, period_label="Q2", declaration_date=date(2026, 5, 1),
                declared_base=Decimal("2000.00"), declared_tax=Decimal("200.00"),
                submitted_by=self.user,
            ).full_clean()

    def test_tax_assessment_total_must_equal_principal_plus_penalty_plus_interest(self):
        """Test: tax assessment total must equal principal plus penalty plus interest."""
        tp = Taxpayer.objects.create(
            taxpayer_number="TP-005", name="Assessment Co", taxpayer_type="company",
            active=True,
        )
        rt = RevenueType.objects.create(
            code="CIT3", name="Corp Tax 3", category="income_tax",
            revenue_account=self.revenue_acct, active=True,
        )
        decl = TaxDeclaration.objects.create(
            reference="DECL-2026-0002", taxpayer=tp, revenue_type=rt,
            fiscal_year=self.fy, period_label="Q1", declaration_date=date(2026, 4, 1),
            declared_base=Decimal("1000.00"), declared_tax=Decimal("100.00"),
            submitted_by=self.user,
        )
        with self.assertRaises(ValidationError):
            TaxAssessment.objects.create(
                reference="ASMT-2026-0001", declaration=decl, taxpayer=tp,
                revenue_type=rt, organization=self.org,
                assessment_date=date(2026, 4, 15), due_date=date(2026, 5, 15),
                principal_amount=Decimal("1000.00"), penalty_amount=Decimal("50.00"),
                interest_amount=Decimal("25.00"), total_due=Decimal("2000.00"),
                issued_by=self.user,
            ).full_clean()

    def test_tax_assessment_outstanding_balance(self):
        """Test: tax assessment outstanding balance."""
        tp = Taxpayer.objects.create(
            taxpayer_number="TP-006", name="Balance Co", taxpayer_type="company",
            active=True,
        )
        rt = RevenueType.objects.create(
            code="CIT4", name="Corp Tax 4", category="income_tax",
            revenue_account=self.revenue_acct, active=True,
        )
        decl = TaxDeclaration.objects.create(
            reference="DECL-2026-0003", taxpayer=tp, revenue_type=rt,
            fiscal_year=self.fy, period_label="Q1", declaration_date=date(2026, 4, 1),
            declared_base=Decimal("1000.00"), declared_tax=Decimal("100.00"),
            submitted_by=self.user,
        )
        asmt = TaxAssessment.objects.create(
            reference="ASMT-2026-0002", declaration=decl, taxpayer=tp,
            revenue_type=rt, organization=self.org,
            assessment_date=date(2026, 4, 15), due_date=date(2026, 5, 15),
            principal_amount=Decimal("1000.00"), penalty_amount=Decimal("50.00"),
            interest_amount=Decimal("25.00"), total_due=Decimal("1075.00"),
            amount_paid=Decimal("500.00"), issued_by=self.user,
        )
        self.assertEqual(asmt.outstanding_balance, Decimal("575.00"))

    def test_revenue_payment_create(self):
        """Test: revenue payment create."""
        tp = Taxpayer.objects.create(
            taxpayer_number="TP-007", name="Payment Co", taxpayer_type="company",
            active=True,
        )
        payment = RevenuePayment.objects.create(
            reference="PAY-2026-0001", taxpayer=tp, bank_account=self.tsa,
            payment_date=date(2026, 5, 1), amount=Decimal("5000.00"),
            payment_method="bank", recorded_by=self.user,
        )
        self.assertEqual(payment.amount, Decimal("5000.00"))

    def test_payment_allocation_create(self):
        """Test: payment allocation create."""
        tp = Taxpayer.objects.create(
            taxpayer_number="TP-008", name="Alloc Co", taxpayer_type="company",
            active=True,
        )
        rt = RevenueType.objects.create(
            code="CIT5", name="Corp Tax 5", category="income_tax",
            revenue_account=self.revenue_acct, active=True,
        )
        decl = TaxDeclaration.objects.create(
            reference="DECL-2026-0004", taxpayer=tp, revenue_type=rt,
            fiscal_year=self.fy, period_label="Q1", declaration_date=date(2026, 4, 1),
            declared_base=Decimal("1000.00"), declared_tax=Decimal("100.00"),
            submitted_by=self.user,
        )
        asmt = TaxAssessment.objects.create(
            reference="ASMT-2026-0003", declaration=decl, taxpayer=tp,
            revenue_type=rt, organization=self.org,
            assessment_date=date(2026, 4, 15), due_date=date(2026, 5, 15),
            principal_amount=Decimal("1000.00"), total_due=Decimal("1000.00"),
            issued_by=self.user,
        )
        payment = RevenuePayment.objects.create(
            reference="PAY-2026-0002", taxpayer=tp, bank_account=self.tsa,
            payment_date=date(2026, 5, 1), amount=Decimal("1000.00"),
            recorded_by=self.user,
        )
        alloc = PaymentAllocation.objects.create(
            payment=payment, assessment=asmt, amount=Decimal("1000.00"),
        )
        self.assertEqual(alloc.amount, Decimal("1000.00"))

    def test_revenue_arrear_create(self):
        """Test: revenue arrear create."""
        tp = Taxpayer.objects.create(
            taxpayer_number="TP-009", name="Arrear Co", taxpayer_type="company",
            active=True,
        )
        rt = RevenueType.objects.create(
            code="CIT6", name="Corp Tax 6", category="income_tax",
            revenue_account=self.revenue_acct, active=True,
        )
        decl = TaxDeclaration.objects.create(
            reference="DECL-2026-0005", taxpayer=tp, revenue_type=rt,
            fiscal_year=self.fy, period_label="Q1", declaration_date=date(2026, 4, 1),
            declared_base=Decimal("1000.00"), declared_tax=Decimal("100.00"),
            submitted_by=self.user,
        )
        asmt = TaxAssessment.objects.create(
            reference="ASMT-2026-0004", declaration=decl, taxpayer=tp,
            revenue_type=rt, organization=self.org,
            assessment_date=date(2026, 4, 15), due_date=date(2026, 5, 15),
            principal_amount=Decimal("1000.00"), total_due=Decimal("1000.00"),
            issued_by=self.user,
        )
        arrear = RevenueArrear.objects.create(
            assessment=asmt, arrear_date=date(2026, 6, 1),
            outstanding_amount=Decimal("1000.00"), aging_days=30,
            status="open",
        )
        self.assertEqual(arrear.outstanding_amount, Decimal("1000.00"))

    def test_revenue_refund_create(self):
        """Test: revenue refund create."""
        tp = Taxpayer.objects.create(
            taxpayer_number="TP-010", name="Refund Co", taxpayer_type="company",
            active=True,
        )
        rt = RevenueType.objects.create(
            code="CIT7", name="Corp Tax 7", category="income_tax",
            revenue_account=self.revenue_acct, active=True,
        )
        refund = RevenueRefund.objects.create(
            reference="REF-2026-0001", taxpayer=tp, revenue_type=rt,
            reason="Overpayment", amount=Decimal("500.00"),
            status="draft", requested_by=self.user,
        )
        self.assertEqual(refund.amount, Decimal("500.00"))

    def test_revenue_exemption_date_range(self):
        """Test: revenue exemption date range."""
        tp = Taxpayer.objects.create(
            taxpayer_number="TP-011", name="Exempt Co", taxpayer_type="company",
            active=True,
        )
        rt = RevenueType.objects.create(
            code="CIT8", name="Corp Tax 8", category="income_tax",
            revenue_account=self.revenue_acct, active=True,
        )
        with self.assertRaises(ValidationError):
            RevenueExemption.objects.create(
                reference="EXE-2026-0001", taxpayer=tp, revenue_type=rt,
                percentage_exempt=Decimal("100.00"), valid_from=date(2026, 6, 1),
                valid_to=date(2026, 1, 1), legal_basis="Act",
                status="draft",
            ).full_clean()

    def test_revenue_exemption_percentage_range(self):
        """Test: revenue exemption percentage range."""
        tp = Taxpayer.objects.create(
            taxpayer_number="TP-012", name="Exempt Co 2", taxpayer_type="company",
            active=True,
        )
        rt = RevenueType.objects.create(
            code="CIT9", name="Corp Tax 9", category="income_tax",
            revenue_account=self.revenue_acct, active=True,
        )
        with self.assertRaises(ValidationError):
            RevenueExemption.objects.create(
                reference="EXE-2026-0002", taxpayer=tp, revenue_type=rt,
                percentage_exempt=Decimal("150.00"), valid_from=date(2026, 1, 1),
                valid_to=date(2026, 12, 31), legal_basis="Act",
                status="draft",
            ).full_clean()

    def test_customs_entry_total_must_match_components(self):
        """Test: customs entry total must match components."""
        tp = Taxpayer.objects.create(
            taxpayer_number="TP-013", name="Customs Co", taxpayer_type="company",
            active=True,
        )
        with self.assertRaises(ValidationError):
            CustomsEntry.objects.create(
                reference="CE-2026-0001", taxpayer=tp,
                declaration_number="DEC-001", entry_date=date(2026, 2, 1),
                customs_value=Decimal("100000.00"), duty_amount=Decimal("10000.00"),
                vat_amount=Decimal("15000.00"), excise_amount=Decimal("5000.00"),
                other_charges=Decimal("2000.00"), total_due=Decimal("100000.00"),
                created_by=self.user,
            ).full_clean()

    def test_non_tax_revenue_bill_outstanding_balance(self):
        """Test: non tax revenue bill outstanding balance."""
        bill = NonTaxRevenueBill.objects.create(
            reference="NTB-2026-0001", payer_name="Payer X",
            organization=self.org,
            revenue_type=RevenueType.objects.create(
                code="FEES", name="Fees", category="fees",
                revenue_account=self.revenue_acct, active=True,
            ),
            description="Service fee", amount=Decimal("5000.00"),
            amount_paid=Decimal("2000.00"), issue_date=date(2026, 2, 1),
            due_date=date(2026, 3, 1), issued_by=self.user,
        )
        self.assertEqual(bill.outstanding_balance, Decimal("3000.00"))

    def test_revenue_forecast_create(self):
        """Test: revenue forecast create."""
        rt = RevenueType.objects.create(
            code="CIT10", name="Corp Tax 10", category="income_tax",
            revenue_account=self.revenue_acct, active=True,
        )
        forecast = RevenueForecast.objects.create(
            fiscal_year=self.fy, revenue_type=rt, organization=self.org,
            forecast_amount=Decimal("10000000.00"), revised_amount=Decimal("9000000.00"),
        )
        self.assertEqual(forecast.forecast_amount, Decimal("10000000.00"))

    def test_revenue_bank_reconciliation_difference_formula(self):
        """Test: revenue bank reconciliation difference formula."""
        rec = RevenueBankReconciliation.objects.create(
            reference="RBR-2026-0001", bank_account=self.tsa,
            statement_date=date(2026, 1, 31), bank_amount=Decimal("1000000.00"),
            system_amount=Decimal("950000.00"), difference=Decimal("50000.00"),
            status="draft", prepared_by=self.user,
        )
        self.assertEqual(rec.difference, Decimal("50000.00"))

    def test_revenue_bank_reconciliation_difference_mismatch_rejected(self):
        """Test: revenue bank reconciliation difference mismatch rejected."""
        with self.assertRaises(ValidationError):
            RevenueBankReconciliation.objects.create(
                reference="RBR-2026-0002", bank_account=self.tsa,
                statement_date=date(2026, 1, 31), bank_amount=Decimal("1000000.00"),
                system_amount=Decimal("950000.00"), difference=Decimal("60000.00"),
                status="draft", prepared_by=self.user,
            ).full_clean()
