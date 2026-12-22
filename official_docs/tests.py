"""Module: tests.
"""
from django.test import TestCase
from accounts.models import User
from official_docs.models import (
    DocumentTemplate, GeneratedDocument, VerificationEvent, DocumentVoidRecord,
)


class OfficialDocsTest(TestCase):
    """OfficialDocsTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("docuser", "doc@test.gov.gm", "pass")

    def test_document_template_create(self):
        """Test: document template create."""
        tmpl = DocumentTemplate.objects.create(
            code="PO-001", name="Purchase Order Template",
            document_type="purchase_order", title="Purchase Order",
            footer_text="Government of The Gambia", include_qr=True, active=True,
        )
        self.assertEqual(tmpl.code, "PO-001")

    def test_document_template_code_unique(self):
        """Test: document template code unique."""
        DocumentTemplate.objects.create(
            code="PO-001", name="Original", document_type="purchase_order",
            title="Original PO", active=True,
        )
        with self.assertRaises(Exception):
            DocumentTemplate.objects.create(
                code="PO-001", name="Dup", document_type="purchase_order",
                title="Dup PO",
            ).full_clean()

    def test_generated_document_create(self):
        """Test: generated document create."""
        tmpl = DocumentTemplate.objects.create(
            code="PV-001", name="Payment Voucher Template",
            document_type="payment_voucher", title="Payment Voucher", active=True,
        )
        doc = GeneratedDocument.objects.create(
            reference="GEN-2026-0001", template=tmpl, module="payables",
            transaction_reference="PV-100", document_type="payment_voucher",
            title="PV 100", verification_code="VC-001",
            file_path="/docs/pv100.pdf", checksum_sha256="abc123",
            generated_by=self.user,
        )
        self.assertEqual(doc.reference, "GEN-2026-0001")

    def test_generated_document_verification_code_unique(self):
        """Test: generated document verification code unique."""
        tmpl = DocumentTemplate.objects.create(
            code="PV-002", name="PV Template 2",
            document_type="payment_voucher", title="PV", active=True,
        )
        GeneratedDocument.objects.create(
            reference="GEN-2026-0002", template=tmpl, module="payables",
            transaction_reference="PV-101", document_type="payment_voucher",
            title="PV 101", verification_code="VC-002",
            file_path="/docs/pv101.pdf", checksum_sha256="abc456",
            generated_by=self.user,
        )
        with self.assertRaises(Exception):
            GeneratedDocument.objects.create(
                reference="GEN-2026-0003", template=tmpl, module="payables",
                transaction_reference="PV-102", document_type="payment_voucher",
                title="PV 102", verification_code="VC-002",
                file_path="/docs/pv102.pdf", checksum_sha256="abc789",
                generated_by=self.user,
            ).full_clean()

    def test_verification_event_create(self):
        """Test: verification event create."""
        tmpl = DocumentTemplate.objects.create(
            code="RF-001", name="Revenue Receipt Template",
            document_type="revenue_receipt", title="Revenue Receipt", active=True,
        )
        doc = GeneratedDocument.objects.create(
            reference="GEN-2026-0004", template=tmpl, module="revenue",
            transaction_reference="RR-200", document_type="revenue_receipt",
            title="RR 200", verification_code="VC-003",
            file_path="/docs/rr200.pdf", checksum_sha256="def123",
            generated_by=self.user,
        )
        event = VerificationEvent.objects.create(
            document=doc, ip_address="192.168.1.1",
            user_agent="Mozilla/5.0", result="valid",
        )
        self.assertEqual(event.result, "valid")

    def test_document_void_record_create(self):
        """Test: document void record create."""
        tmpl = DocumentTemplate.objects.create(
            code="CF-001", name="Commitment Certificate Template",
            document_type="commitment_certificate", title="Commitment Certificate",
            active=True,
        )
        doc = GeneratedDocument.objects.create(
            reference="GEN-2026-0005", template=tmpl, module="commitments",
            transaction_reference="CC-300", document_type="commitment_certificate",
            title="CC 300", verification_code="VC-004",
            file_path="/docs/cc300.pdf", checksum_sha256="ghi123",
            generated_by=self.user,
        )
        void = DocumentVoidRecord.objects.create(
            document=doc, reason="Duplicate issuance", voided_by=self.user,
        )
        self.assertEqual(void.reason, "Duplicate issuance")
