"""Module: services.
"""
from collections import Counter, defaultdict
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from .models import AnomalyAlert, AnomalyRule
from audit.models import AuditLog
from payables.models import SupplierInvoice, PaymentVoucher
from payroll.models import PayrollEntry
from commitments.models import BudgetControlLog
from advances.models import StaffAdvance
from ledger.models import JournalEntry
from procurement.models import PurchaseRequisition

def _seq(prefix, fiscal_year=None):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix, fiscal_year=fiscal_year)


def _alert_exists(rule, module, tx_ref, description):
    """alert exists."""
    return AnomalyAlert.objects.filter(
        rule=rule, module=module, transaction_reference=tx_ref,
        description=description, status__in=["open","investigating","confirmed"]
    ).exists()

def create_alert(rule, module, tx_ref, description, severity="medium", amount=None, organization=None):
    """create alert."""
    if _alert_exists(rule, module, tx_ref, description):
        return None
    return AnomalyAlert.objects.create(
        reference=_seq("ALT"),
        rule=rule,
        module=module,
        transaction_reference=tx_ref,
        description=description,
        severity=severity,
        amount=amount,
        organization=organization,
    )

def run_anomaly_scan(user=None):
    """run anomaly scan."""
    created = 0

    # Duplicate supplier invoices - database blocks exact duplicate, but scan historical/pre-migration anomalies
    rule = AnomalyRule.objects.filter(rule_type="duplicate_supplier_invoice", enabled=True).first()
    if rule:
        seen = defaultdict(list)
        for inv in SupplierInvoice.objects.select_related("supplier","organization"):
            key = (inv.supplier_id, inv.supplier_invoice_number.strip().lower())
            seen[key].append(inv)
        for group in seen.values():
            if len(group) > 1:
                for inv in group:
                    if create_alert(rule, "payables", inv.reference,
                                    f"Duplicate supplier invoice number detected: {inv.supplier_invoice_number}",
                                    "high", inv.gross_amount, inv.organization):
                        created += 1

    # Duplicate payroll bank account
    rule = AnomalyRule.objects.filter(rule_type="duplicate_bank_account", enabled=True).first()
    if rule:
        grouped = defaultdict(list)
        for entry in PayrollEntry.objects.select_related("employee","payroll_run"):
            grouped[(entry.payroll_run_id, entry.bank_account_number)].append(entry)
        for group in grouped.values():
            if len(group) > 1:
                for entry in group:
                    if create_alert(rule, "payroll", entry.payroll_run.reference,
                                    f"Duplicate payroll bank account {entry.bank_account_number}",
                                    "critical", entry.net_pay, entry.employee.organization):
                        created += 1

    # Large payment vouchers
    rule = AnomalyRule.objects.filter(rule_type="large_payment", enabled=True).first()
    if rule and rule.threshold_amount is not None:
        for pv in PaymentVoucher.objects.filter(net_amount__gte=rule.threshold_amount).select_related("organization"):
            if create_alert(rule, "payables", pv.reference,
                            f"Payment voucher exceeds configured threshold D{rule.threshold_amount}",
                            "high", pv.net_amount, pv.organization):
                created += 1

    # Over-budget attempts
    rule = AnomalyRule.objects.filter(rule_type="over_budget_attempt", enabled=True).first()
    if rule:
        for log in BudgetControlLog.objects.filter(result="failed").select_related("organization"):
            if create_alert(rule, "commitments", log.transaction_reference,
                            f"Budget control failure: {log.message}",
                            "high", log.requested_amount, log.organization):
                created += 1

    # Repeated failed controls
    rule = AnomalyRule.objects.filter(rule_type="repeated_failed_controls", enabled=True).first()
    if rule:
        by_org = defaultdict(list)
        for log in BudgetControlLog.objects.filter(result="failed").select_related("organization"):
            by_org[log.organization_id].append(log)
        for logs in by_org.values():
            if len(logs) >= 3:
                latest = logs[-1]
                if create_alert(rule, "commitments", latest.transaction_reference,
                                f"Organization has {len(logs)} failed budget-control attempts.",
                                "critical", latest.requested_amount, latest.organization):
                    created += 1

    # Overdue advances
    rule = AnomalyRule.objects.filter(rule_type="overdue_advance", enabled=True).first()
    if rule:
        for adv in StaffAdvance.objects.filter(status="overdue").select_related("organization"):
            if create_alert(rule, "advances", adv.reference,
                            f"Advance overdue with outstanding balance D{adv.outstanding_balance}",
                            "high", adv.outstanding_balance, adv.organization):
                created += 1

    # Manual journals
    rule = AnomalyRule.objects.filter(rule_type="manual_journal", enabled=True).first()
    if rule:
        for j in JournalEntry.objects.filter(source_module="ledger").select_related("organization"):
            if create_alert(rule, "ledger", j.reference,
                            "Manual General Ledger journal requires audit review.",
                            "medium", None, j.organization):
                created += 1

    if user:
        AuditLog.objects.create(
            user=user, action="other", module="audit_compliance",
            record_reference="ANOMALY-SCAN",
            description=f"Anomaly scan completed; {created} new alert(s) created."
        )
    return created

def flag_overdue_actions():
    """flag overdue actions."""
    from .models import CorrectiveAction
    today = timezone.now().date()
    return CorrectiveAction.objects.filter(
        status__in=["not_started","in_progress"],
        due_date__lt=today
    ).update(status="overdue")
