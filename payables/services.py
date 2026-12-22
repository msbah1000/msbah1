"""Module: services.
"""
from internal_controls.services import enforce_sod
from workflow.services import create_approval_request
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from audit.models import AuditLog
from commitments.services import liquidate_commitment
from workflow.models import ApprovalRequest
from .models import SupplierInvoice, InvoiceMatchResult, PaymentVoucher
from ledger.services import create_source_journal, get_posting_configuration

def _seq(prefix, fiscal_year):
    """seq."""
    from core.sequences import next_reference
    return next_reference(prefix, fiscal_year=fiscal_year)


def received_value_for_po(po):
    """received value for po."""
    total = Decimal("0.00")
    for item in po.items.all():
        total += item.received_quantity * item.unit_price
    return total

@transaction.atomic
def run_three_way_match(invoice):
    """run three way match."""
    # Matching links related records using keys/tolerance rules.
    locked = SupplierInvoice.objects.select_for_update().select_related("purchase_order", "supplier").get(pk=invoice.pk)
    if locked.status in {"approved", "paid"}:
        existing = getattr(locked, "match_result", None)
        invoice.refresh_from_db()
        return existing
    po = locked.purchase_order
    po_amount = po.total_amount
    received_value = received_value_for_po(po)
    inv_amount = locked.gross_amount

    messages = []
    passed = True

    if locked.supplier_id != po.supplier_id:
        passed = False
        messages.append("Supplier mismatch between invoice and purchase order.")

    if inv_amount > po_amount:
        passed = False
        messages.append("Invoice amount exceeds purchase order amount.")

    if inv_amount > received_value:
        passed = False
        messages.append("Invoice amount exceeds value of goods/services received.")

    result, _ = InvoiceMatchResult.objects.update_or_create(
        invoice=locked,
        defaults={
            "po_amount":po_amount,
            "received_value":received_value,
            "invoice_amount":inv_amount,
            "result":"passed" if passed else "failed",
            "message":" ".join(messages) if messages else "PO, receipt and invoice matched successfully.",
        }
    )
    if locked.status not in {"submitted", "approved", "paid"}:
        locked.status = "matched" if passed else "exception"
        locked.match_notes = result.message
        locked.save(update_fields=["status","match_notes"])
    try:
        invoice.refresh_from_db()
    except Exception:
        pass
    return result

@transaction.atomic
def submit_invoice(invoice, user):
    """submit invoice."""
    # Submission moves record into approval workflow after validation checks.
    invoice = SupplierInvoice.objects.select_for_update().get(pk=invoice.pk)
    if invoice.status == "submitted":
        return invoice
    match = run_three_way_match(invoice)
    if not match or match.result != "passed":
        raise ValueError(match.message if match else "Invoice match result missing.")
    if invoice.status not in {"draft", "matched", "exception"}:
        raise ValueError("Only draft/matched invoices can be submitted.")
    invoice.status = "submitted"
    if hasattr(invoice, "submitted_by_id"):
        invoice.submitted_by = user
        if hasattr(invoice, "submitted_at"):
            invoice.submitted_at = timezone.now()
            invoice.save(update_fields=["status", "submitted_by", "submitted_at"])
        else:
            invoice.save(update_fields=["status", "submitted_by"])
    else:
        invoice.save(update_fields=["status"])
    create_approval_request(
        module="payables", reference=invoice.reference,
        title=f"Supplier Invoice {invoice.supplier_invoice_number}",
        submitted_by=user, amount=invoice.net_amount
    )
    AuditLog.objects.create(
        user=user, action="update", module="payables",
        record_reference=invoice.reference, description="Supplier invoice submitted for approval."
    )
    return invoice

@transaction.atomic
def approve_invoice(invoice, user):
    """approve invoice."""
    # Approval step enforces status/permission/segregation rules before state change.
    invoice = SupplierInvoice.objects.select_for_update().select_related("organization", "purchase_order__requisition__budget_line").get(pk=invoice.pk)
    if invoice.status == "approved":
        return invoice
    creator_id = getattr(invoice, "created_by_id", None) or getattr(invoice, "submitted_by_id", None)
    if creator_id == user.id and not getattr(user, "is_superuser", False):
        raise ValueError("Segregation of duties: invoice creator cannot approve the invoice.")
    match = run_three_way_match(invoice)
    if not match or match.result != "passed":
        raise ValueError(match.message if match else "Invoice match result missing.")
    if invoice.status != "submitted":
        # keep compatibility: allow matched invoices if workflow is not used, but still require match pass
        if invoice.status not in {"matched"}:
            raise ValueError("Only submitted/matched invoices can be approved.")
    invoice.status = "approved"
    invoice.approved_by = user
    invoice.approved_at = timezone.now()
    invoice.save(update_fields=["status","approved_by","approved_at"])
    ApprovalRequest.objects.filter(reference=invoice.reference, status="pending").update(
        status="approved", decided_at=timezone.now()
    )

    # AP sub-ledger -> General Ledger recognition:
    # Dr expenditure/asset from the originating budget line
    # Cr Accounts Payable control account
    cfg = get_posting_configuration(invoice.organization)
    expense_account = invoice.purchase_order.requisition.budget_line.account
    total_liability = invoice.gross_amount + invoice.tax_amount
    journal = create_source_journal(
        organization=invoice.organization,
        date=invoice.invoice_date,
        description=f"AP invoice recognition {invoice.reference} - {invoice.supplier.legal_name}",
        source_module="accounts_payable",
        source_reference=invoice.reference,
        user=user,
        lines=[
            {"account": expense_account, "description": invoice.supplier_invoice_number, "debit": total_liability, "credit": Decimal("0.00")},
            {"account": cfg.accounts_payable_account, "description": f"Supplier liability {invoice.supplier.legal_name}", "debit": Decimal("0.00"), "credit": total_liability},
        ],
        auto_post=True,
    )
    invoice.recognition_journal = journal
    invoice.save(update_fields=["recognition_journal"])

    AuditLog.objects.create(
        user=user, action="approve", module="payables",
        record_reference=invoice.reference, description="Supplier invoice approved."
    )

@transaction.atomic
def create_payment_voucher(invoice, user):
    """create payment voucher."""
    # Creates a new record/document in controlled initial state.
    invoice = SupplierInvoice.objects.select_for_update().select_related(
        "supplier", "purchase_order__requisition__fiscal_year", "purchase_order__requisition__budget_line", "organization"
    ).get(pk=invoice.pk)
    if invoice.status != "approved":
        raise ValueError("Only approved invoices can generate payment vouchers.")
    existing = PaymentVoucher.objects.filter(invoice=invoice).exclude(status="rejected").order_by("-id").first()
    if existing:
        return existing

    supplier = invoice.supplier
    fy = invoice.purchase_order.requisition.fiscal_year
    deductions = invoice.retention_amount + invoice.other_deductions
    net = invoice.net_amount

    pv = PaymentVoucher.objects.create(
        reference=_seq("PV", fy),
        invoice=invoice,
        organization=invoice.organization,
        budget_line=invoice.purchase_order.requisition.budget_line,
        purpose=invoice.purchase_order.requisition.purpose,
        amount_excluding_tax=invoice.gross_amount,
        tax_vat_amount=invoice.tax_amount,
        amount_including_tax=invoice.gross_amount + invoice.tax_amount,
        payee_name=supplier.legal_name,
        gross_amount=invoice.gross_amount + invoice.tax_amount,
        total_deductions=deductions,
        net_amount=net,
        bank_name=supplier.bank_name,
        bank_account_name=supplier.bank_account_name,
        bank_account_number=supplier.bank_account_number,
        prepared_by=user,
    )
    AuditLog.objects.create(
        user=user, action="create", module="payables",
        record_reference=pv.reference, description=f"Payment voucher created for {invoice.reference}."
    )
    return pv


def _require_role(user, group_name):
    """require role."""
    from core.tenancy import has_group
    if not has_group(user, group_name):
        raise PermissionError(f"You must belong to the '{group_name}' role to perform this action.")

def _require_mda_user_for_voucher(voucher, user):
    """require mda user for voucher."""
    from core.tenancy import ensure_same_tenant, is_agd_user
    if is_agd_user(user) and not getattr(user, "is_superuser", False):
        raise PermissionError("AGD (Accountant General's Department) cannot perform MDA approval stages.")
    ensure_same_tenant(user, voucher.organization)

def _require_agd_user(user):
    """require agd user."""
    from core.tenancy import is_agd_user
    if not is_agd_user(user):
        raise PermissionError("This stage can only be processed by AGD (Accountant General's Department).")

@transaction.atomic
def submit_voucher(voucher, user):
    """submit voucher."""
    # Submission moves record into approval workflow after validation checks.
    voucher = PaymentVoucher.objects.select_for_update().select_related("organization", "prepared_by").get(pk=voucher.pk)
    _require_mda_user_for_voucher(voucher, user)
    if voucher.status != "draft":
        raise ValueError("Only a draft voucher can be submitted.")
    if voucher.prepared_by_id != user.id and not getattr(user, "is_superuser", False):
        raise PermissionError("Only the voucher preparer can submit this voucher.")
    voucher.status = "submitted"
    voucher.save(update_fields=["status"])
    create_approval_request(
        module="payables",
        reference=voucher.reference,
        title=f"MDA Voucher Approval 1 - {voucher.payee_name}",
        submitted_by=user,
        amount=voucher.net_amount
    )
    AuditLog.objects.create(
        user=user, action="update", module="payables",
        record_reference=voucher.reference,
        description=f"Voucher submitted by {voucher.organization} for MDA Approver 1."
    )
    return voucher

@transaction.atomic
def mda_approve_1(voucher, user):
    """mda approve 1."""
    # Approval step enforces status/permission/segregation rules before state change.
    voucher = PaymentVoucher.objects.select_for_update().select_related("organization", "prepared_by").get(pk=voucher.pk)
    _require_mda_user_for_voucher(voucher, user)
    _require_role(user, "MDA Voucher Approver 1")
    if voucher.status == "mda_approved_1":
        return voucher
    if voucher.status != "submitted":
        raise ValueError("Voucher is not awaiting MDA Approver 1.")
    if voucher.prepared_by_id == user.id and not getattr(user, "is_superuser", False):
        raise PermissionError("MDA Approver 1 must be different from the voucher preparer.")
    enforce_sod(
        module="payables", transaction_type="payment_voucher",
        role_users={"preparer": voucher.prepared_by, "mda_approver_1": user},
    )
    voucher.mda_approver_1 = user
    voucher.mda_approved_1_at = timezone.now()
    voucher.status = "mda_approved_1"
    voucher.save(update_fields=["mda_approver_1","mda_approved_1_at","status"])
    AuditLog.objects.create(
        user=user, action="approve", module="payables",
        record_reference=voucher.reference, description="MDA Approver 1 approved payment voucher."
    )
    return voucher

@transaction.atomic
def mda_approve_2(voucher, user):
    """mda approve 2."""
    # Approval step enforces status/permission/segregation rules before state change.
    voucher = PaymentVoucher.objects.select_for_update(of=("self",)).select_related("organization", "prepared_by", "mda_approver_1").get(pk=voucher.pk)
    _require_mda_user_for_voucher(voucher, user)
    _require_role(user, "MDA Voucher Approver 2")
    if voucher.status == "mda_approved_2":
        return voucher
    if voucher.status != "mda_approved_1":
        raise ValueError("Voucher is not awaiting MDA Approver 2.")
    enforce_sod(
        module="payables", transaction_type="payment_voucher",
        role_users={
            "preparer": voucher.prepared_by,
            "mda_approver_1": voucher.mda_approver_1,
            "mda_approver_2": user,
        },
    )
    if voucher.prepared_by_id == user.id and not getattr(user, "is_superuser", False):
        raise ValueError("MDA Approver 2 must be different from the voucher preparer.")
    if voucher.mda_approver_1_id == user.id and not getattr(user, "is_superuser", False):
        raise ValueError("MDA Approver 2 must be different from MDA Approver 1.")
    voucher.mda_approver_2 = user
    voucher.mda_approved_2_at = timezone.now()
    voucher.approved_by = user  # backward-compatible final MDA approver field
    voucher.approved_at = timezone.now()
    voucher.status = "mda_approved_2"
    voucher.save(update_fields=[
        "mda_approver_2","mda_approved_2_at","approved_by","approved_at","status"
    ])
    ApprovalRequest.objects.filter(reference=voucher.reference, status="pending").update(
        status="approved", decided_at=timezone.now()
    )
    AuditLog.objects.create(
        user=user, action="approve", module="payables",
        record_reference=voucher.reference,
        description="MDA Approver 2 approved voucher; voucher transferred to AGD (Accountant General's Department)."
    )
    return voucher

@transaction.atomic
def agd_approve_1(voucher, user):
    """agd approve 1."""
    # Approval step enforces status/permission/segregation rules before state change.
    voucher = PaymentVoucher.objects.select_for_update(of=("self",)).select_related("mda_approver_2").get(pk=voucher.pk)
    _require_agd_user(user)
    _require_role(user, "AGD Voucher Approver 1")
    if voucher.status == "agd_approved_1":
        return voucher
    if voucher.status != "mda_approved_2":
        raise ValueError("Voucher has not completed both MDA approval stages.")
    if voucher.mda_approver_2_id == user.id and not getattr(user, "is_superuser", False):
        raise ValueError("AGD Approver 1 must be different from MDA Approver 2.")
    enforce_sod(
        module="payables", transaction_type="payment_voucher",
        role_users={"mda_approver_2": voucher.mda_approver_2, "agd_approver_1": user},
    )
    voucher.agd_approver_1 = user
    voucher.agd_approved_1_at = timezone.now()
    voucher.status = "agd_approved_1"
    voucher.save(update_fields=["agd_approver_1","agd_approved_1_at","status"])
    AuditLog.objects.create(
        user=user, action="approve", module="payables",
        record_reference=voucher.reference,
        description="AGD Approver 1 processed payment voucher."
    )
    return voucher

@transaction.atomic
def agd_approve_2(voucher, user):
    """agd approve 2."""
    # Approval step enforces status/permission/segregation rules before state change.
    voucher = PaymentVoucher.objects.select_for_update(of=("self",)).select_related("agd_approver_1").get(pk=voucher.pk)
    _require_agd_user(user)
    _require_role(user, "AGD Voucher Approver 2")
    if voucher.status == "authorized":
        return voucher
    if voucher.status != "agd_approved_1":
        raise ValueError("Voucher is not awaiting AGD Approver 2.")
    if voucher.agd_approver_1_id == user.id and not getattr(user, "is_superuser", False):
        raise ValueError("AGD Approver 2 must be different from AGD Approver 1.")
    enforce_sod(
        module="payables", transaction_type="payment_voucher",
        role_users={"agd_approver_1": voucher.agd_approver_1, "agd_approver_2": user},
    )
    voucher.agd_approver_2 = user
    voucher.agd_approved_2_at = timezone.now()
    voucher.authorized_by = user  # backward-compatible final authorization field
    voucher.authorized_at = timezone.now()
    voucher.status = "authorized"
    voucher.save(update_fields=[
        "agd_approver_2","agd_approved_2_at","authorized_by","authorized_at","status"
    ])
    AuditLog.objects.create(
        user=user, action="approve", module="payables",
        record_reference=voucher.reference,
        description="AGD Approver 2 approved and authorized Government payment."
    )
    return voucher

# Backward-compatible function names used by older URLs/code.
def approve_voucher(voucher, user):
    """approve voucher."""
    # Approval step enforces status/permission/segregation rules before state change.
    return mda_approve_1(voucher, user)

def authorize_voucher(voucher, user):
    """authorize voucher."""
    return agd_approve_2(voucher, user)

@transaction.atomic
def mark_voucher_paid(voucher, user, payment_reference, bank_gl_account=None):
    """mark voucher paid."""
    from core.tenancy import is_agd_user, has_group
    voucher = PaymentVoucher.objects.select_for_update().select_related("invoice", "organization").get(pk=voucher.pk)
    if voucher.status == "paid":
        return voucher
    if not is_agd_user(user):
        raise PermissionError("Only AGD (Accountant General's Department) can execute Government payments.")
    if not (has_group(user, "AGD Payment Officer") or has_group(user, "AGD Voucher Approver 2")):
        raise PermissionError("You are not assigned to an AGD payment execution role.")
    if voucher.status != "authorized":
        raise ValueError("Voucher must complete MDA Approver 1, MDA Approver 2, AGD Approver 1 and AGD Approver 2 before payment.")
    if not (payment_reference or "").strip():
        raise ValueError("Payment reference is required.")
    voucher.status = "paid"
    voucher.paid_at = voucher.paid_at or timezone.now()
    voucher.payment_reference = payment_reference.strip()
    voucher.save(update_fields=["status","paid_at","payment_reference"])

    invoice = voucher.invoice
    invoice.status = "paid"
    invoice.save(update_fields=["status"])

    # AP settlement -> General Ledger:
    # Dr Accounts Payable for the full recognized liability
    # Cr Bank for the net payment
    # Cr retention/withholding liability for deductions
    cfg = get_posting_configuration(voucher.organization)
    full_liability = voucher.amount_including_tax
    lines = [
        {"account": cfg.accounts_payable_account, "description": f"Settle {invoice.reference}", "debit": full_liability, "credit": Decimal("0.00")},
        {"account": bank_gl_account or cfg.default_bank_account, "description": payment_reference, "debit": Decimal("0.00"), "credit": voucher.net_amount},
    ]
    deductions = full_liability - voucher.net_amount
    if deductions > 0:
        deduction_account = cfg.withholding_tax_account or cfg.retention_payable_account
        if not deduction_account:
            raise ValueError("Payment has deductions but no withholding/retention GL account is configured.")
        lines.append({
            "account": deduction_account,
            "description": f"Deductions on {voucher.reference}",
            "debit": Decimal("0.00"), "credit": deductions
        })

    settlement_journal = create_source_journal(
        organization=voucher.organization,
        date=timezone.localdate(),
        description=f"AP settlement {voucher.reference} - {voucher.payee_name}",
        source_module="accounts_payable_payment",
        source_reference=voucher.reference,
        user=user,
        lines=lines,
        auto_post=True,
    )
    voucher.settlement_journal = settlement_journal
    voucher.save(update_fields=["settlement_journal"])

    commitment = invoice.purchase_order.commitment
    liquidate_commitment(
        commitment,
        invoice.gross_amount,
        user,
        source_module="payables",
        source_reference=voucher.reference,
        remarks=f"Liquidation from payment voucher {voucher.reference}"
    )

    AuditLog.objects.create(
        user=user, action="update", module="payables",
        record_reference=voucher.reference,
        description=f"AGD Government payment executed. Payment reference: {payment_reference}"
    )
