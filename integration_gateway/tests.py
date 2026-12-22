"""Module: tests.
"""
from datetime import date

from django.core.exceptions import ValidationError
from django.test import TestCase

from integration_gateway.models import (
    ExternalSystem,
    IntegrationEndpoint,
    WebhookSecurityProfile,
)
from integration_gateway.services import (
    create_inbound_message,
    assert_financial_posting_allowed,
)

from ledger.models import FiscalYear, AccountingPeriod
from system_admin.models import ApiClient
import hashlib
import hmac
from django.urls import reverse


class IntegrationGatewayTests(TestCase):
    """IntegrationGatewayTests."""
    def setUp(self):
        """setUp."""
        self.fy = FiscalYear.objects.create(
            name="2026",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
            is_current=True,
            is_closed=False,
        )

        self.period = AccountingPeriod.objects.create(
            fiscal_year=self.fy,
            period_no=1,
            name="January",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 31),
            is_open=True,
        )

        self.system = ExternalSystem.objects.create(
            code="TESTBANK",
            name="Test Bank",
            system_type="bank",
            status="active",
            supports_inbound=True,
            supports_outbound=True,
        )

        self.endpoint = IntegrationEndpoint.objects.create(
            system=self.system,
            code="PAYMENT-STATUS",
            name="Payment Status",
            path="/payments/status",
            method="POST",
            active=True,
        )

    def test_duplicate_idempotency_key_is_rejected(self):
        """Test: duplicate idempotency key is rejected."""
        create_inbound_message(
            endpoint=self.endpoint,
            payload={"reference": "P1"},
            idempotency_key="KEY-1",
        )

        with self.assertRaises(ValidationError):
            create_inbound_message(
                endpoint=self.endpoint,
                payload={"reference": "P1"},
                idempotency_key="KEY-1",
            )

    def test_external_posting_is_blocked_by_default(self):
        """Test: external posting is blocked by default."""
        with self.assertRaises(ValidationError):
            assert_financial_posting_allowed(self.endpoint)

    def test_inbound_webhook_rejects_invalid_hmac(self):
        """Test: signed webhook replay protection is enforced."""
        raw_key = "test-secret"
        ApiClient.objects.create(
            name="Test Client",
            client_id="TEST",
            api_key_hash=hashlib.sha256(raw_key.encode()).hexdigest(),
            active=True,
        )
        WebhookSecurityProfile.objects.create(
            endpoint=self.endpoint,
            require_https=False,
            require_hmac=True,
            replay_protection=True,
            active=True,
        )
        url = reverse(
            "integration_gateway:inbound_webhook",
            kwargs={"system_code": "TESTBANK", "endpoint_code": "PAYMENT-STATUS"},
        )
        response = self.client.post(
            url,
            data='{"reference":"P1"}',
            content_type="application/json",
            HTTP_X_CLIENT_ID="TEST",
            HTTP_X_API_KEY=raw_key,
            HTTP_IDEMPOTENCY_KEY="KEY-HMAC-1",
            HTTP_X_GIFMIS_SIGNATURE="invalid",
        )
        self.assertEqual(response.status_code, 401)

    def test_inbound_webhook_accepts_valid_hmac(self):
        """Test: a valid HMAC signature accepts the webhook."""
        raw_key = "test-secret"
        ApiClient.objects.create(
            name="Test Client",
            client_id="TEST",
            api_key_hash=hashlib.sha256(raw_key.encode()).hexdigest(),
            active=True,
        )
        WebhookSecurityProfile.objects.create(
            endpoint=self.endpoint,
            require_https=False,
            require_hmac=True,
            replay_protection=True,
            active=True,
        )
        body = '{"reference":"P1"}'
        signature = hmac.new(
            raw_key.encode(),
            body.encode(),
            hashlib.sha256,
        ).hexdigest()
        url = reverse(
            "integration_gateway:inbound_webhook",
            kwargs={"system_code": "TESTBANK", "endpoint_code": "PAYMENT-STATUS"},
        )
        response = self.client.post(
            url,
            data=body,
            content_type="application/json",
            HTTP_X_CLIENT_ID="TEST",
            HTTP_X_API_KEY=raw_key,
            HTTP_IDEMPOTENCY_KEY="KEY-HMAC-2",
            HTTP_X_GIFMIS_SIGNATURE="sha256=" + signature,
        )
        self.assertEqual(response.status_code, 202)