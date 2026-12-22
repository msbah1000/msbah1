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
from receivables.models import Customer, ReceivableInvoice, ReceivableReceipt, ReceiptAllocation, ARCreditNote, BadDebtWriteOff


class ReceivablesTest(TestCase):
    """ReceivablesTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("aruser", "ar@test.gov.gm", "pass")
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
        self.ar_acct = Account.objects.create(
            code="1201", name="Accounts Receivable", account_type="asset",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.bank_acct = Account.objects.create(
            code="1101", name="TSB Main", account_type="asset",
            posting_allowed=True, active=True, coa_version=self.version,
        )
        self.treasury_account = GovernmentBankAccount.objects.create(
            account_code="TSA-001", bank_name="Central Bank", account_name="TSB Main",
            account_number="12345678", currency="GMD", account_type="tsa",
            organization=self.org, current_balance=Decimal("1000000.00"),
            gl_account=self.bank_acct, is_primary_treasury_account=True,
            is_tsa_member=True, status="active",
        )

    def test_customer_create(self):
        """Test: customer create."""
        customer = Customer.objects.create(
            code="CUST-001", name="Test Business Ltd",
            customer_type="business", tax_id="TIN-001", active=True,
        )
        self.assertEqual(customer.code, "CUST-001")
        self.assertTrue(customer.active)

    def test_customer_code_unique(self):
        """Test: customer code unique."""
        Customer.objects.create(
            code="CUST-001", name="Original Customer", customer_type="business",
        )
        with self.assertRaises(Exception):
            Customer.objects.create(
                code="CUST-001", name="Dup Customer", customer_type="business",
            )

    def test_receivable_invoice_create(self):
        """Test: receivable invoice create."""
        customer = Customer.objects.create(
            code="CUST-001", name="Test Business Ltd", customer_type="business", active=True,
        )
        inv = ReceivableInvoice.objects.create(
            reference="AR-INV-2026-0001", organization=self.org, customer=customer,
            invoice_date=date(2026, 2, 1), due_date=date(2026, 3, 1),
            description="Consulting services", revenue_account=self.revenue_acct,
            amount_excluding_tax=Decimal("100000.00"), tax_vat_amount=Decimal("15000.00"),
            total_amount=Decimal("115000.00"), status="draft", created_by=self.user,
        )
        self.assertEqual(inv.total_amount, Decimal("115000.00"))
        self.assertEqual(inv.outstanding_amount, Decimal("115000.00"))

    def test_receivable_invoice_total_must_equal_tax_plus_amount(self):
        """Test: receivable invoice total must equal tax plus amount."""
        customer = Customer.objects.create(
            code="CUST-001", name="Test Business Ltd", customer_type="business", active=True,
        )
        inv = ReceivableInvoice(
            reference="AR-INV-2026-0002", organization=self.org, customer=customer,
            invoice_date=date(2026, 2, 1), due_date=date(2026, 3, 1),
            description="Test", revenue_account=self.revenue_acct,
            amount_excluding_tax=Decimal("100000.00"), tax_vat_amount=Decimal("15000.00"),
            total_amount=Decimal("200000.00"), status="draft", created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            inv.full_clean()

    def test_receivable_invoice_due_before_invoice_rejected(self):
        """Test: receivable invoice due before invoice rejected."""
        customer = Customer.objects.create(
            code="CUST-001", name="Test Business Ltd", customer_type="business", active=True,
        )
        inv = ReceivableInvoice(
            reference="AR-INV-2026-0003", organization=self.org, customer=customer,
            invoice_date=date(2026, 3, 1), due_date=date(2026, 2, 1),
            description="Test", revenue_account=self.revenue_acct,
            amount_excluding_tax=Decimal("100000.00"), tax_vat_amount=Decimal("0.00"),
            total_amount=Decimal("100000.00"), status="draft", created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            inv.full_clean()

    def test_receivable_receipt_create(self):
        """Test: receivable receipt create."""
        customer = Customer.objects.create(
            code="CUST-001", name="Test Business Ltd", customer_type="business", active=True,
        )
        receipt = ReceivableReceipt.objects.create(
            reference="AR-RCPT-2026-0001", organization=self.org, customer=customer,
            receipt_date=date(2026, 2, 15), amount=Decimal("50000.00"),
            payment_method="bank", bank_account=self.treasury_account,
            received_by=self.user,
        )
        self.assertEqual(receipt.amount, Decimal("50000.00"))

    def test_receipt_negative_amount_rejected(self):
        """Test: receipt negative amount rejected."""
        customer = Customer.objects.create(
            code="CUST-001", name="Test Business Ltd", customer_type="business", active=True,
        )
        receipt = ReceivableReceipt(
            reference="AR-RCPT-2026-0002", organization=self.org, customer=customer,
            receipt_date=date(2026, 2, 15), amount=Decimal("-100.00"),
            payment_method="bank", received_by=self.user,
        )
        with self.assertRaises(ValidationError):
            receipt.full_clean()

    def test_receipt_allocation(self):
        """Test: receipt allocation."""
        customer = Customer.objects.create(
            code="CUST-001", name="Test Business Ltd", customer_type="business", active=True,
        )
        inv = ReceivableInvoice.objects.create(
            reference="AR-INV-2026-0004", organization=self.org, customer=customer,
            invoice_date=date(2026, 2, 1), due_date=date(2026, 3, 1),
            description="Services", revenue_account=self.revenue_acct,
            amount_excluding_tax=Decimal("100000.00"), tax_vat_amount=Decimal("0.00"),
            total_amount=Decimal("100000.00"), status="approved", created_by=self.user,
        )
        receipt = ReceivableReceipt.objects.create(
            reference="AR-RCPT-2026-0003", organization=self.org, customer=customer,
            receipt_date=date(2026, 2, 15), amount=Decimal("50000.00"),
            payment_method="bank", received_by=self.user,
        )
        allocation = ReceiptAllocation.objects.create(
            receipt=receipt, invoice=inv, amount=Decimal("50000.00"),
        )
        self.assertEqual(allocation.amount, Decimal("50000.00"))
        inv.amount_paid = Decimal("50000.00")
        inv.save()
        inv.refresh_from_db()
        self.assertEqual(inv.outstanding_amount, Decimal("50000.00"))

    def test_allocation_different_customer_rejected(self):
        """Test: allocation different customer rejected."""
        customer1 = Customer.objects.create(
            code="CUST-001", name="Customer One", customer_type="business", active=True,
        )
        customer2 = Customer.objects.create(
            code="CUST-002", name="Customer Two", customer_type="business", active=True,
        )
        inv = ReceivableInvoice.objects.create(
            reference="AR-INV-2026-0005", organization=self.org, customer=customer1,
            invoice_date=date(2026, 2, 1), due_date=date(2026, 3, 1),
            description="Services", revenue_account=self.revenue_acct,
            amount_excluding_tax=Decimal("100000.00"), tax_vat_amount=Decimal("0.00"),
            total_amount=Decimal("100000.00"), status="approved", created_by=self.user,
        )
        receipt = ReceivableReceipt.objects.create(
            reference="AR-RCPT-2026-0004", organization=self.org, customer=customer2,
            receipt_date=date(2026, 2, 15), amount=Decimal("50000.00"),
            payment_method="bank", received_by=self.user,
        )
        alloc = ReceiptAllocation(
            receipt=receipt, invoice=inv, amount=Decimal("50000.00"),
        )
        with self.assertRaises(ValidationError):
            alloc.full_clean()

    def test_allocation_exceeds_outstanding_rejected(self):
        """Test: allocation exceeds outstanding rejected."""
        customer = Customer.objects.create(
            code="CUST-001", name="Test Business Ltd", customer_type="business", active=True,
        )
        inv = ReceivableInvoice.objects.create(
            reference="AR-INV-2026-0006", organization=self.org, customer=customer,
            invoice_date=date(2026, 2, 1), due_date=date(2026, 3, 1),
            description="Services", revenue_account=self.revenue_acct,
            amount_excluding_tax=Decimal("100000.00"), tax_vat_amount=Decimal("0.00"),
            total_amount=Decimal("100000.00"), status="approved", created_by=self.user,
        )
        receipt = ReceivableReceipt.objects.create(
            reference="AR-RCPT-2026-0005", organization=self.org, customer=customer,
            receipt_date=date(2026, 2, 15), amount=Decimal("200000.00"),
            payment_method="bank", received_by=self.user,
        )
        alloc = ReceiptAllocation(
            receipt=receipt, invoice=inv, amount=Decimal("150000.00"),
        )
        with self.assertRaises(ValidationError):
            alloc.full_clean()

    def test_ar_credit_note_create(self):
        """Test: ar credit note create."""
        customer = Customer.objects.create(
            code="CUST-001", name="Test Business Ltd", customer_type="business", active=True,
        )
        inv = ReceivableInvoice.objects.create(
            reference="AR-INV-2026-0007", organization=self.org, customer=customer,
            invoice_date=date(2026, 2, 1), due_date=date(2026, 3, 1),
            description="Services", revenue_account=self.revenue_acct,
            amount_excluding_tax=Decimal("100000.00"), tax_vat_amount=Decimal("0.00"),
            total_amount=Decimal("100000.00"), status="approved", created_by=self.user,
        )
        cn = ARCreditNote.objects.create(
            reference="AR-CN-2026-0001", organization=self.org, invoice=inv,
            date=date(2026, 2, 15), reason="Overbilling", amount=Decimal("20000.00"),
            status="draft", created_by=self.user,
        )
        self.assertEqual(cn.amount, Decimal("20000.00"))

    def test_bad_debt_writeoff_create(self):
        """Test: bad debt writeoff create."""
        customer = Customer.objects.create(
            code="CUST-001", name="Test Business Ltd", customer_type="business", active=True,
        )
        inv = ReceivableInvoice.objects.create(
            reference="AR-INV-2026-0008", organization=self.org, customer=customer,
            invoice_date=date(2026, 2, 1), due_date=date(2026, 3, 1),
            description="Services", revenue_account=self.revenue_acct,
            amount_excluding_tax=Decimal("100000.00"), tax_vat_amount=Decimal("0.00"),
            total_amount=Decimal("100000.00"), status="approved", created_by=self.user,
        )
        woff = BadDebtWriteOff.objects.create(
            reference="AR-WO-2026-0001", organization=self.org, invoice=inv,
            date=date(2026, 3, 1), reason="Insolvency", amount=Decimal("100000.00"),
            status="draft",
        )
        self.assertEqual(woff.amount, Decimal("100000.00"))
