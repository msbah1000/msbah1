"""Module: tests.
"""
from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date
from accounts.models import User
from organizations.models import OrganizationUnit
from ledger.models import FiscalYear
from audit_compliance.models import (
    Risk, AuditPlan, AuditEngagement, AuditFinding, CorrectiveAction,
    AnomalyRule, AnomalyAlert,
)


class AuditComplianceTest(TestCase):
    """AuditComplianceTest."""
    def setUp(self):
        """setUp."""
        self.user = User.objects.create_superuser("audituser", "audit@test.gov.gm", "pass")
        self.org = OrganizationUnit.objects.create(
            code="BE05", name="Ministry Five", unit_type="ministry", be_code="05",
        )
        self.fy = FiscalYear.objects.create(
            name="2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            is_current=True, is_closed=False,
        )

    def test_risk_create(self):
        """Test: risk create."""
        risk = Risk.objects.create(
            reference="RISK-001", organization=self.org, category="Financial",
            title="Budget overrun", likelihood=3, impact=4,
            inherent_level="high", owner_name="CFO", status="open",
            created_by=self.user,
        )
        self.assertEqual(risk.score, 12)

    def test_risk_likelihood_range(self):
        """Test: risk likelihood range."""
        with self.assertRaises(ValidationError):
            Risk.objects.create(
                reference="RISK-002", organization=self.org, category="Financial",
                title="Bad", likelihood=6, impact=3, created_by=self.user,
            ).full_clean()

    def test_risk_impact_range(self):
        """Test: risk impact range."""
        with self.assertRaises(ValidationError):
            Risk.objects.create(
                reference="RISK-003", organization=self.org, category="Financial",
                title="Bad", likelihood=3, impact=0, created_by=self.user,
            ).full_clean()

    def test_risk_code_unique(self):
        """Test: risk code unique."""
        Risk.objects.create(
            reference="RISK-001", organization=self.org, category="Financial",
            title="Original", created_by=self.user,
        )
        with self.assertRaises(Exception):
            Risk.objects.create(
                reference="RISK-001", organization=self.org, category="Financial",
                title="Dup", created_by=self.user,
            )

    def test_audit_plan_create(self):
        """Test: audit plan create."""
        plan = AuditPlan.objects.create(
            reference="AP-2026-0001", fiscal_year=self.fy, title="Annual Audit",
            scope="All ministries", status="draft", prepared_by=self.user,
        )
        self.assertEqual(plan.reference, "AP-2026-0001")

    def test_audit_engagement_create(self):
        """Test: audit engagement create."""
        plan = AuditPlan.objects.create(
            reference="AP-2026-0002", fiscal_year=self.fy, title="Annual Audit",
            status="approved", prepared_by=self.user,
        )
        eng = AuditEngagement.objects.create(
            reference="AE-2026-0001", plan=plan, organization=self.org,
            title="Revenue Audit", audit_type="compliance",
            start_date=date(2026, 2, 1), end_date=date(2026, 3, 1),
            lead_auditor=self.user, objectives="Check revenue",
            status="planned",
        )
        self.assertEqual(eng.reference, "AE-2026-0001")

    def test_audit_engagement_end_before_start_rejected(self):
        """Test: audit engagement end before start rejected."""
        plan = AuditPlan.objects.create(
            reference="AP-2026-0003", fiscal_year=self.fy, title="Annual Audit",
            status="approved", prepared_by=self.user,
        )
        with self.assertRaises(ValidationError):
            AuditEngagement(
                reference="AE-2026-0002", plan=plan, organization=self.org,
                title="Bad", audit_type="compliance",
                start_date=date(2026, 3, 1), end_date=date(2026, 2, 1),
                lead_auditor=self.user, objectives="Test",
            ).full_clean()

    def test_audit_finding_create(self):
        """Test: audit finding create."""
        plan = AuditPlan.objects.create(
            reference="AP-2026-0004", fiscal_year=self.fy, title="Annual Audit",
            status="approved", prepared_by=self.user,
        )
        eng = AuditEngagement.objects.create(
            reference="AE-2026-0003", plan=plan, organization=self.org,
            title="Revenue Audit", audit_type="compliance",
            start_date=date(2026, 2, 1), end_date=date(2026, 3, 1),
            lead_auditor=self.user, objectives="Check revenue",
        )
        finding = AuditFinding.objects.create(
            reference="AF-2026-0001", engagement=eng, title="Missing receipts",
            condition="No receipts found", recommendation="Implement controls",
            risk_rating="high", created_by=self.user,
        )
        self.assertEqual(finding.risk_rating, "high")

    def test_corrective_action_create(self):
        """Test: corrective action create."""
        plan = AuditPlan.objects.create(
            reference="AP-2026-0005", fiscal_year=self.fy, title="Annual Audit",
            status="approved", prepared_by=self.user,
        )
        eng = AuditEngagement.objects.create(
            reference="AE-2026-0004", plan=plan, organization=self.org,
            title="Revenue Audit", audit_type="compliance",
            start_date=date(2026, 2, 1), end_date=date(2026, 3, 1),
            lead_auditor=self.user, objectives="Check revenue",
        )
        finding = AuditFinding.objects.create(
            reference="AF-2026-0002", engagement=eng, title="Missing receipts",
            condition="No receipts", recommendation="Implement controls",
            risk_rating="high", created_by=self.user,
        )
        action = CorrectiveAction.objects.create(
            reference="CA-2026-0001", finding=finding, action="Implement receipt tracking",
            owner_name="Finance Officer", due_date=date(2026, 4, 1),
            status="in_progress",
        )
        self.assertEqual(action.status, "in_progress")

    def test_anomaly_rule_create(self):
        """Test: anomaly rule create."""
        rule = AnomalyRule.objects.create(
            code="RULE-001", name="Large Payment",
            rule_type="large_payment", threshold_amount=Decimal("1000000.00"),
            enabled=True,
        )
        self.assertEqual(rule.code, "RULE-001")

    def test_anomaly_alert_create(self):
        """Test: anomaly alert create."""
        rule = AnomalyRule.objects.create(
            code="RULE-002", name="Duplicate", rule_type="duplicate_supplier_invoice",
            enabled=True,
        )
        alert = AnomalyAlert.objects.create(
            reference="ALERT-2026-0001", rule=rule, module="payables",
            transaction_reference="INV-001", organization=self.org,
            amount=Decimal("50000.00"), severity="high",
            description="Possible duplicate invoice", status="open",
        )
        self.assertEqual(alert.severity, "high")
