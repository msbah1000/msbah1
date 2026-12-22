"""Module: tests.
"""
from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal
from accounts.models import User
from organizations.models import OrganizationUnit
from system_admin.models import (
    SystemSetting, RoleProfile, ApprovalMatrix, UserSecurityProfile,
    Notification, IntegrationEndpoint, IntegrationLog, ApiClient, BackupRecord,
)


class SystemAdminTest(TestCase):
    """SystemAdminTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("sysuser", "sys@test.gov.gm", "pass")
        self.org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )

    def test_system_setting_create(self):
        """Test: system setting create."""
        setting = SystemSetting.objects.create(
            key="APP_NAME", value="GIFMIS", data_type="string",
            description="Application name", sensitive=False, updated_by=self.user,
        )
        self.assertEqual(setting.key, "APP_NAME")

    def test_system_setting_key_unique(self):
        """Test: system setting key unique."""
        SystemSetting.objects.create(
            key="APP_NAME", value="Original", data_type="string",
        )
        with self.assertRaises(Exception):
            SystemSetting.objects.create(
                key="APP_NAME", value="Dup", data_type="string",
            ).full_clean()

    def test_role_profile_create(self):
        """Test: role profile create."""
        from django.contrib.auth.models import Group
        group = Group.objects.create(name="Accountants")
        rp = RoleProfile.objects.create(
            code="ACCT", name="Accountant", django_group=group,
            is_system_role=False, active=True,
        )
        self.assertEqual(rp.code, "ACCT")

    def test_approval_matrix_create(self):
        """Test: approval matrix create."""
        from django.contrib.auth.models import Group
        maker_group = Group.objects.create(name="Makers")
        checker_group = Group.objects.create(name="Checkers")
        approver_group = Group.objects.create(name="Approvers")
        matrix = ApprovalMatrix.objects.create(
            module="payables", transaction_type="invoice",
            min_amount=Decimal("0.00"), max_amount=Decimal("1000000.00"),
            maker_role=RoleProfile.objects.create(
                code="MAKER", name="Maker", django_group=maker_group,
            ),
            checker_role=RoleProfile.objects.create(
                code="CHECKER", name="Checker", django_group=checker_group,
            ),
            approver_role=RoleProfile.objects.create(
                code="APPROVER", name="Approver", django_group=approver_group,
            ),
            requires_second_approver=True, active=True,
        )
        self.assertEqual(matrix.module, "payables")

    def test_approval_matrix_max_below_min_rejected(self):
        """Test: approval matrix max below min rejected."""
        from django.contrib.auth.models import Group
        g1 = Group.objects.create(name="G1")
        g2 = Group.objects.create(name="G2")
        g3 = Group.objects.create(name="G3")
        with self.assertRaises(ValidationError):
            ApprovalMatrix.objects.create(
                module="payables", transaction_type="invoice",
                min_amount=Decimal("1000000.00"), max_amount=Decimal("500000.00"),
                maker_role=RoleProfile.objects.create(
                    code="MAKER2", name="Maker2", django_group=g1,
                ),
                checker_role=RoleProfile.objects.create(
                    code="CHECKER2", name="Checker2", django_group=g2,
                ),
                approver_role=RoleProfile.objects.create(
                    code="APPROVER2", name="Approver2", django_group=g3,
                ),
            ).full_clean()

    def test_user_security_profile_create(self):
        """Test: user security profile create."""
        usp = UserSecurityProfile.objects.create(
            user=self.user, mfa_required=True, mfa_enrolled=True,
            account_locked=False, session_timeout_minutes=30,
        )
        self.assertTrue(usp.mfa_required)

    def test_notification_create(self):
        """Test: notification create."""
        n = Notification.objects.create(
            recipient=self.user, notification_type="approval",
            title="Approval Needed", message="Please approve invoice",
            module="payables", read=False,
        )
        self.assertFalse(n.read)

    def test_integration_endpoint_create(self):
        """Test: integration endpoint create."""
        ep = IntegrationEndpoint.objects.create(
            code="IFMIS", name="IFMIS Gateway", base_url="https://ifmis.gov.gm",
            auth_type="api_key", enabled=True, timeout_seconds=30,
        )
        self.assertEqual(ep.code, "IFMIS")

    def test_integration_log_create(self):
        """Test: integration log create."""
        ep = IntegrationEndpoint.objects.create(
            code="IFMIS2", name="IFMIS 2", base_url="https://ifmis2.gov.gm",
        )
        log = IntegrationLog.objects.create(
            endpoint=ep, direction="outbound", operation="send_invoice",
            correlation_id="CORR-001", status="success",
            request_payload={"key": "value"}, response_payload={"status": "ok"},
            http_status=200,
        )
        self.assertEqual(log.status, "success")

    def test_api_client_create(self):
        """Test: api client create."""
        client = ApiClient.objects.create(
            name="Mobile App", client_id="mobile-001",
            api_key_hash="hash123", active=True,
        )
        self.assertEqual(client.client_id, "mobile-001")

    def test_api_client_client_id_unique(self):
        """Test: api client client id unique."""
        ApiClient.objects.create(
            name="Original", client_id="mobile-001", api_key_hash="hash123",
        )
        with self.assertRaises(Exception):
            ApiClient.objects.create(
                name="Dup", client_id="mobile-001", api_key_hash="hash",
            ).full_clean()

    def test_backup_record_create(self):
        """Test: backup record create."""
        br = BackupRecord.objects.create(
            backup_type="database", file_path="/backups/db.sql",
            checksum_sha256="abc123", size_bytes=1024,
            status="completed", initiated_by=self.user,
        )
        self.assertEqual(br.status, "completed")
